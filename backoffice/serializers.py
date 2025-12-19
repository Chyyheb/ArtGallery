from rest_framework import serializers

class SalesPredictionSerializer(serializers.Serializer):
    date = serializers.DateField()
    prediction = serializers.FloatField()

class RecommendationSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()
    score = serializers.FloatField()


