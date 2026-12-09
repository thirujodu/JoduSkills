from rest_framework import serializers


class PaymentVerificationSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    razorpay_order_id = serializers.CharField(max_length=160)
    razorpay_payment_id = serializers.CharField(max_length=160)
    razorpay_signature = serializers.RegexField(r"^[a-fA-F0-9]{64}$")


class PaymentCancellationSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)


class PaymentFailureSerializer(serializers.Serializer):
    payment_id = serializers.IntegerField(min_value=1)
    razorpay_payment_id = serializers.CharField(max_length=160)
