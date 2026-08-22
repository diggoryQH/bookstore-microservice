from rest_framework import serializers


class RecommendationSerializer(serializers.Serializer):
    customer_id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    score = serializers.FloatField()
    reason = serializers.CharField()


class InteractionLogSerializer(serializers.Serializer):
    """
    Validates incoming interaction log payloads.
    action must be one of: click, cart, purchase
    """
    user_id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    action = serializers.ChoiceField(choices=['click', 'cart', 'purchase'])
    product_name = serializers.CharField(required=False, default="")
    category = serializers.CharField(required=False, default="")


class ChatRequestSerializer(serializers.Serializer):
    user_id = serializers.IntegerField()
    message = serializers.CharField()
