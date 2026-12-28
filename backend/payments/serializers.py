""""Request and response shapes for the payments API."""

from rest_framework import serializers

from .models import Payment


class StartPaymentSerializer(serializers.Serializer):
    """Input for starting a payment. The amount is never accepted from the browser."""

    reservation_id = serializers.IntegerField(min_value=1)


class PaymentSerializer(serializers.ModelSerializer):
    """A payment as its guest sees it."""

    class Meta:
        model = Payment
        fields = [
            "id",
            "reservation",
            "purpose",
            "amount",
            "currency",
            "status",
            "failure_message",
            "receipt_url",
            "created_at",
        ]


class StartedPaymentSerializer(serializers.Serializer):
    """Output of starting a payment."""

    client_secret = serializers.CharField()
    payment = PaymentSerializer()


class PaymentErrorSerializer(serializers.Serializer):
    """Error body for a payment that can't go ahead."""

    code = serializers.CharField()
    detail = serializers.CharField()

