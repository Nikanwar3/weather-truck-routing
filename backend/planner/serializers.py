from rest_framework import serializers

ALLOWED_INTERVALS = (10, 25, 50)


class TripRequestSerializer(serializers.Serializer):
    origin = serializers.CharField(max_length=255)
    destination = serializers.CharField(max_length=255)
    departure_datetime = serializers.DateTimeField()
    load_weight_lb = serializers.FloatField(min_value=0, max_value=200_000)
    checkpoint_interval_miles = serializers.ChoiceField(choices=ALLOWED_INTERVALS, default=25)
