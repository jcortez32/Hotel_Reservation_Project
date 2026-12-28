"""Payment endpoints. The rules live in ``services.py``."""

import logging

import stripe
from django.conf import settings
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework.generics import RetrieveAPIView
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from reservations.models import Reservation

from . import services
from .models import Payment
from .serializers import (
    PaymentErrorSerializer,
    PaymentSerializer,
    StartedPaymentSerializer,
    StartPaymentSerializer,
)

logger = logging.getLogger(__name__)


class StartPaymentView(APIView):
    """Start, or resume, paying for one of the user's own held reservations."""

    @extend_schema(
        request=StartPaymentSerializer,
        responses={
            200: StartedPaymentSerializer,
            409: PaymentErrorSerializer,
            502: PaymentErrorSerializer,
        },
    )
    def post(self, request):
        """Return the client secret that Stripe's Payment Element needs."""
        serializer = StartPaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # Someone else's reservation gives a 404, the same as one that doesn't exist.
        reservation = get_object_or_404(
            Reservation, pk=serializer.validated_data["reservation_id"], guest=request.user
        )
        try:
            payment, client_secret = services.start_booking_payment(reservation.pk)
        except services.PaymentError as error:
            return Response({"code": error.code, "detail": error.message}, status=409)
        except stripe.StripeError:
            logger.exception("Stripe failed while starting reservation %s", reservation.pk)
            return Response(
                {
                    "code": "payment_unavailable",
                    "detail": "We can't take payments right now. Please try again shortly.",
                },
                status=502,
            )
        return Response(
            {"client_secret": client_secret, "payment": PaymentSerializer(payment).data}
        )


class PaymentDetailView(RetrieveAPIView):
    """Show one of the user's own payments. The frontend polls this after paying."""

    serializer_class = PaymentSerializer
    queryset = Payment.objects.none()  # Lets the OpenAPI schema infer the ID type.

    def get_queryset(self):
        """Limit guests to payments on their own reservations."""
        return Payment.objects.filter(reservation__guest=self.request.user)


class StripeWebhookView(APIView):
    """Receive events from Stripe.

    Stripe has no login here, so the signature check is what proves that a
    request is genuine.
    """

    authentication_classes = []
    permission_classes = [AllowAny]

    @extend_schema(exclude=True)
    def post(self, request):
        """Verify the event, then update the payment it is about."""
        try:
            # request.body is the raw bytes. The signature won't match parsed JSON.
            event = stripe.Webhook.construct_event(
                request.body,
                request.headers.get("Stripe-Signature"),
                settings.STRIPE_WEBHOOK_SECRET,
            )
        except (ValueError, stripe.SignatureVerificationError):
            logger.warning("Rejected a Stripe webhook with a bad signature or body")
            return Response(status=400)

        if event.type.startswith("payment_intent."):
            # An exception here returns a 500, which makes Stripe try again later.
            services.sync_payment(event.data.object.id)
        return Response(status=200)
