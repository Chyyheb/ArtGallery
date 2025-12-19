from django.db import models
from core.models import Event
from django.utils import timezone

class EventRating(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='ai_ratings')
    score = models.FloatField(verbose_name="Score IA (sur 10)")
    confidence = models.FloatField(verbose_name="Niveau de confiance IA")
    analysis = models.TextField(verbose_name="Analyse détaillée")
    criteria_breakdown = models.JSONField(default=dict, verbose_name="Détail par critère")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "Rating IA"
        verbose_name_plural = "Ratings IA"

    def __str__(self):
        return f"Rating {self.score}/10 - {self.event.titre}"