"""Payment business rules. This is the only module that talks to Stripe.

How a booking payment works:

1. ``start_booking_payment`` creates a Stripe PaymentIntent and returns its
   ``client_secret`` to the browser.
2. The browser sends the card details straight to Stripe.
3. Stripe calls our webhook, which runs ``sync_payment``. That is the only
   place a payment is marked as paid and a reservation is confirmed.
"""

import logging
from uuid import uuid4

import stripe
from django.conf import settings
from django.db import transaction
from django.utils import timezone

from reservations.models import Reservation

from .models import Payment

logger = logging.getLogger(__name__)


class PaymentError(Exception):
    """A payment can't go ahead, for a reason the guest can be told.

    Attributes:
        code: Stable identifier the frontend can switch on.
        message: Text that is safe to show to the guest.
    """

    def __init__(self, code, message):
        """Store the error code and the guest-facing message."""
        super().__init__(message)
        self.code = code
        self.message = message


def get_stripe_client():
    """Return a Stripe client that uses our secret key."""
    return stripe.StripeClient(settings.STRIPE_SECRET_KEY, max_network_retries=2)


def to_cents(amount):
    """Convert a two-decimal ``Decimal`` in dollars to the whole cents Stripe expects."""
    return int(amount * 100)


def start_booking_payment(reservation_id):
    """Create the PaymentIntent for a held reservation, or reuse the existing one.

    Calling this twice is safe. A double-click or a retry after a declined
    card gets the same PaymentIntent back, and Stripe lets a PaymentIntent
    succeed only once.

    Args:
        reservation_id: ID of the reservation to pay for. The caller must
            already have checked that it belongs to the user.

    Returns:
        A ``(payment, client_secret)`` tuple.

    Raises:
        PaymentError: If the reservation can't be paid for right now.
        stripe.StripeError: If Stripe is unreachable or rejects the request.
    """
    payment = _get_or_create_open_payment(reservation_id)
    client = get_stripe_client()

    if payment.stripe_payment_intent_id:
        intent = client.v1.payment_intents.retrieve(payment.stripe_payment_intent_id)
    else:
        # The payment row is already saved, so if this call times out the next
        # attempt sends the same idempotency key and gets the same intent.
        intent = client.v1.payment_intents.create(
            {
                "amount": to_cents(payment.amount),
                "currency": payment.currency,
                # Cards include Apple Pay and Google Pay. Slower methods, such as
                # bank debits, could settle long after the hold has expired.
                "allowed_payment_method_types": ["card"],
                "metadata": {
                    "payment_id": str(payment.pk),
                    "reservation_id": str(payment.reservation_id),
                },
            },
            {"idempotency_key": payment.idempotency_key},
        )
        # Update one column only, so a webhook that got here first isn't undone.
        Payment.objects.filter(pk=payment.pk).update(stripe_payment_intent_id=intent.id)
        payment.stripe_payment_intent_id = intent.id

    if intent.status in ("succeeded", "processing"):
        raise PaymentError("payment_processing", "Your payment is already being processed.")
    if intent.status == "canceled":
        sync_payment(intent.id)
        raise PaymentError("payment_canceled", "That payment was canceled. Please try again.")
    return payment, intent.client_secret


@transaction.atomic
def _get_or_create_open_payment(reservation_id):
    """Return the reservation's one unfinished booking payment.

    Locking the reservation row makes simultaneous requests take turns, so
    they can't each create a payment.
    """
    reservation = Reservation.objects.select_for_update().get(pk=reservation_id)

    if reservation.status == Reservation.Status.CONFIRMED:
        raise PaymentError("already_paid", "This reservation is already paid.")
    if (
        reservation.status != Reservation.Status.HELD
        or reservation.hold_expires_at <= timezone.now()
    ):
        raise PaymentError("hold_expired", "Your hold on this room has expired. Please book again.")
    if reservation.total_price <= 0:
        raise PaymentError("nothing_to_pay", "This reservation has nothing to pay.")

    payment = reservation.payments.filter(
        purpose=Payment.Purpose.BOOKING,
        status__in=[Payment.Status.PENDING, Payment.Status.FAILED],
    ).first()
    if payment is None:
        return Payment.objects.create(
            reservation=reservation,
            amount=reservation.total_price,
            idempotency_key=f"booking-{uuid4()}",
        )
    if payment.amount != reservation.total_price:
        raise PaymentError("price_changed", "The price has changed. Please book again.")
    return payment


def sync_payment(payment_intent_id):
    """Copy a PaymentIntent's current state from Stripe into our database.

    Stripe can deliver webhooks twice or out of order. Asking Stripe for the
    current state, rather than trusting the event's snapshot, makes both
    harmless.

    Args:
        payment_intent_id: Stripe ID, such as ``pi_123``.

    Returns:
        The payment, or ``None`` if the PaymentIntent isn't one of ours.
    """
    if not Payment.objects.filter(stripe_payment_intent_id=payment_intent_id).exists():
        logger.warning("Ignoring unknown PaymentIntent %s", payment_intent_id)
        return None

    intent = get_stripe_client().v1.payment_intents.retrieve(
        payment_intent_id, {"expand": ["latest_charge"]}
    )

    with transaction.atomic():
        # Lock the reservation before the payment, the same order as above.
        reservation = Reservation.objects.select_for_update().get(
            payments__stripe_payment_intent_id=payment_intent_id
        )
        payment = Payment.objects.select_for_update().get(
            stripe_payment_intent_id=payment_intent_id
        )
        if payment.status == Payment.Status.SUCCEEDED:
            return payment  # Already handled: this is a repeat delivery.

        if intent.status == "succeeded":
            payment.status = Payment.Status.SUCCEEDED
            payment.failure_message = ""
            payment.receipt_url = intent.latest_charge.receipt_url or ""
            if payment.purpose == Payment.Purpose.BOOKING:
                _confirm_reservation(reservation, payment)
        elif intent.status == "canceled":
            payment.status = Payment.Status.CANCELED
        elif intent.status == "requires_payment_method" and intent.last_payment_error:
            payment.status = Payment.Status.FAILED
            message = intent.last_payment_error.message or "Your payment was declined."
            payment.failure_message = message[:255]
        payment.save()
    return payment


def _confirm_reservation(reservation, payment):
    """Confirm a paid reservation, or flag the payment if the room was released."""
    if reservation.status == Reservation.Status.HELD:
        reservation.status = Reservation.Status.CONFIRMED
        reservation.save(update_fields=["status", "updated_at"])
        return
    # The guest paid after the hold was released, so someone else may have the
    # room. TODO: refund automatically once the refund service exists.
    payment.metadata["needs_refund"] = True
    logger.error(
        "Payment %s succeeded but reservation %s is %s: refund needed",
        payment.pk,
        reservation.pk,
        reservation.status,
    )
