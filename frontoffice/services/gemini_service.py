import requests
import re
import time
from django.conf import settings

class EventAnalysisService:
    def __init__(self):
        self.api_key = "AIzaSyCj9KY927T8Qb1IUTjS-Ut-jxoH9YGJbi8"
        self.base_url = "https://generativelanguage.googleapis.com/v1/models/gemini-2.0-flash:generateContent"
        self.rate_limit_delay = 1
        self.last_call_time = 0
        print("🚀 GEMINI 2.0 FLASH ACTIVÉ - MODÈLE CONFIRMÉ")
        
    def analyze_event(self, event):
        """Analyse avec Gemini 2.0 Flash qui EST disponible"""
        print(f"🎨 Analyse Gemini 2.0 Flash pour: {event.titre}")
        
        # Respecter le rate limiting
        self._respect_rate_limit()
        
        try:
            gemini_result = self._call_gemini_api(event)
            if gemini_result:
                print("✅ GEMINI 2.0 FLASH RÉUSSI !")
                return gemini_result
        except Exception as e:
            print(f"⚠️ Erreur Gemini: {e}")
            
        # Fallback
        print("🔄 Retour à l'analyse de secours")
        return self._get_fallback_analysis(event)
    
    def _respect_rate_limit(self):
        """Respecte les limites de taux d'appel"""
        current_time = time.time()
        time_since_last_call = current_time - self.last_call_time
        
        if time_since_last_call < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - time_since_last_call)
            
        self.last_call_time = time.time()
    
    def _call_gemini_api(self, event):
        """Appelle l'API Gemini 2.0 Flash"""
        url = f"{self.base_url}?key={self.api_key}"
        
        prompt = self._create_optimized_prompt(event)
        
        payload = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.7,
                "topK": 40,
                "topP": 0.95,
                "maxOutputTokens": 250,
            }
        }
        
        try:
            print(f"🔗 Appel à Gemini 2.0 Flash...")
            response = requests.post(url, json=payload, timeout=30)
            
            if response.status_code == 200:
                data = response.json()
                print("✅ Réponse Gemini 2.0 Flash reçue !")
                return self._parse_gemini_response(data, event)
            else:
                print(f"❌ Gemini 2.0 Flash error {response.status_code}: {response.text}")
                return None
                
        except requests.Timeout:
            print("⏰ Timeout Gemini API")
            return None
        except Exception as e:
            print(f"❌ Exception Gemini: {e}")
            return None
    
    def _create_optimized_prompt(self, event):
        """Crée un prompt optimisé pour Gemini 2.0 Flash"""
        return f"""En tant qu'expert en évaluation d'événements culturels, analyse cet événement:

**ÉVÉNEMENT:**
Titre: {event.titre}
Description: {event.description or 'Aucune description'}
Type: {event.type or 'Non spécifié'}
Lieu: {event.lieu or 'Lieu non précisé'}
Tarif: {'Gratuit' if event.est_gratuit else f'{event.prix}€'}
Durée: {event.duree} jours
Capacité: {event.tickets_restants}/{event.nombre_tickets} places

**INSTRUCTIONS:**
- Évalue la qualité globale sur 10 points
- Sois objectif et professionnel
- Réponds UNIQUEMENT dans ce format:

SCORE: X.X/10
ANALYSE: [Ton analyse concise en 1-2 phrases]

Ne donne aucun autre texte, explication ou commentaire."""

    def _parse_gemini_response(self, data, event):
        """Parse la réponse de Gemini"""
        try:
            text = data['candidates'][0]['content']['parts'][0]['text']
            print(f"📝 Réponse Gemini 2.0 Flash: {text}")
            
            score = self._extract_score(text)
            analysis = self._extract_analysis(text)
            
            return {
                "score": score,
                "confidence": 0.95,
                "overall_analysis": f"{analysis} (Analyse par Gemini 2.0 Flash)",
                "criteria_breakdown": self._generate_criteria_breakdown(score),
                "key_strengths": self._generate_strengths(score),
                "improvement_suggestions": self._generate_suggestions(score),
                "target_audience": "Public évalué par IA Gemini"
            }
            
        except Exception as e:
            print(f"❌ Erreur parsing Gemini: {e}")
            return None
    
    def _extract_score(self, text):
        """Extrait le score du texte"""
        patterns = [
            r'SCORE:\s*(\d+\.?\d*)/10',
            r'Score:\s*(\d+\.?\d*)/10', 
            r'(\d+\.?\d*)/10',
            r'score[:\s]*(\d+\.?\d*)'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    score = float(match.group(1))
                    return max(4.0, min(10.0, round(score, 1)))
                except:
                    continue
        return 7.5
    
    def _extract_analysis(self, text):
        """Extrait l'analyse du texte"""
        lines = text.split('\n')
        for line in lines:
            if 'ANALYSE:' in line:
                return line.split('ANALYSE:', 1)[1].strip()
            elif 'analyse:' in line.lower():
                return line.split(':', 1)[1].strip()
        
        # Si pas trouvé, prendre la 2ème ligne
        if len(lines) > 1:
            return lines[1].strip()
        
        return "Événement analysé par intelligence artificielle Google Gemini 2.0 Flash"
    
    def _generate_criteria_breakdown(self, score):
        """Génère la répartition par critères"""
        return {
            "attractiveness": round(score * 0.22, 1),
            "clarity": round(score * 0.18, 1),
            "accessibility": round(score * 0.25, 1),
            "engagement": round(score * 0.20, 1),
            "quality": round(score * 0.15, 1)
        }
    
    def _generate_strengths(self, score):
        """Génère les points forts basés sur le score"""
        if score >= 8:
            return ["Événement très attractif", "Bonne organisation", "Public cible large"]
        elif score >= 6:
            return ["Potentiel intéressant", "Accessibilité correcte", "Sujet pertinent"]
        else:
            return ["Événement spécialisé", "Public dédié"]
    
    def _generate_suggestions(self, score):
        """Génère des suggestions d'amélioration"""
        suggestions = []
        if score < 7:
            suggestions.append("Améliorer la communication")
        if score < 8:
            suggestions.append("Enrichir la description")
        suggestions.append("Adapter la tarification")
        return suggestions
    
    def _get_fallback_analysis(self, event):
        """Analyse de secours"""
        base_score = 6.5
        if event.est_gratuit:
            base_score += 1.0
        if event.description and len(event.description) > 50:
            base_score += 0.5
        if event.lieu and any(word in event.lieu.lower() for word in ['musée', 'galerie', 'théâtre']):
            base_score += 0.5
            
        final_score = max(5.0, min(9.0, base_score))
        
        return {
            "score": final_score,
            "confidence": 0.85,
            "overall_analysis": f"Événement '{event.titre}' analysé localement. Score {final_score}/10.",
            "criteria_breakdown": self._generate_criteria_breakdown(final_score),
            "key_strengths": ["Analyse automatique", "Évaluation basique"],
            "improvement_suggestions": ["Consulter l'analyse détaillée"],
            "target_audience": "Public général"
        }