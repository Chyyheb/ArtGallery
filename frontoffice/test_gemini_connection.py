# test_gemini_connection.py
import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ArtGalery.settings')
django.setup()

from frontoffice.services.gemini_service import EventAnalysisService

class MockEvent:
    def __init__(self):
        self.titre = "Concert de Jazz Moderne"
        self.description = "Un concert exceptionnel de jazz contemporain avec des artistes internationaux"
        self.type = "Concert"
        self.lieu = "Salle de concert principale"
        self.est_gratuit = False
        self.prix = 25
        self.duree = 1
        self.tickets_restants = 45
        self.nombre_tickets = 100

service = EventAnalysisService()
event = MockEvent()
result = service.analyze_event(event)
print("✅ Résultat:", result)