# core/ai_utils.py
import json
import re
from collections import Counter
from typing import Tuple, List, Dict, Any

STOPWORDS_FR = {
    "le","la","les","de","des","du","un","une","et","à","a","en","pour","avec",
    "dans","sur","par","est","au","aux","ce","cette","ces","qui","que","ou","mais",
    "se","son","sa","ses","ne","pas","nous","vous","il","elle","ils","elles"
}

def build_recommendation_prompt_from_fields(title: str, description: str, type_: str, lieu: str, oeuvres_titles: str) -> str:
    parts = [
        f"Titre: {title or ''}",
        f"Description: {description or ''}",
        f"Type: {type_ or ''}",
        f"Lieu: {lieu or ''}",
        f"Oeuvres déjà sélectionnées: {oeuvres_titles or ''}"
    ]
    prompt = "\n".join(parts) + (
        "\n\nOBJECTIF: Propose une liste de mots-clés et/ou titres d'œuvres pertinents pour cet événement. "
        "Réponds de préférence en JSON : {\"keywords\": [...], \"titles\": [...] }."
    )
    return prompt

def call_provider_generate(prompt: str, task: str = 'recommend') -> str:
    raise NotImplementedError("Implémente call_provider_generate(prompt, task) pour utiliser un LLM externe.")

def _simple_keyword_extraction(text: str, top_n: int = 8) -> List[str]:
    if not text:
        return []
    txt = text.lower()
    txt = re.sub(r'[^a-z0-9éèêàùâîôçëäöù -]', ' ', txt)
    words = [w for w in re.split(r'\s+', txt) if w and w not in STOPWORDS_FR and len(w) > 2]
    counts = Counter(words)
    return [w for w, _ in counts.most_common(top_n)]

def parse_provider_recommendation(text: str) -> Dict[str, List[str]]:
    try:
        parsed = json.loads(text)
        if isinstance(parsed, dict):
            return {
                'keywords': parsed.get('keywords', []) or [],
                'titles': parsed.get('titles', []) or []
            }
    except Exception:
        pass

    lines = [l.strip() for l in text.splitlines() if l.strip()]
    keywords = []
    titles = []
    for l in lines:
        if l.startswith('[') and l.endswith(']'):
            try:
                arr = json.loads(l)
                if isinstance(arr, list) and all(isinstance(x, str) for x in arr):
                    keywords.extend(arr)
                    continue
            except Exception:
                pass
        if len(l.split()) <= 3:
            parts = [p.strip() for p in l.split(',') if p.strip()]
            keywords.extend(parts)
        else:
            titles.append(l)
    if not keywords:
        keywords = _simple_keyword_extraction(" ".join(lines), top_n=8)
    return {'keywords': keywords, 'titles': titles}

def _match_oeuvres_by_keywords(keywords: List[str], limit: int = 6) -> List[Dict[str, Any]]:
    """
    Version améliorée avec fallbacks multiples
    """
    if not keywords:
        print("❌ Aucun mot-clé fourni pour la recherche")
        return []
    
    try:
        from core.models import Oeuvre
    except Exception as e:
        print(f"❌ Erreur import Oeuvre: {e}")
        return []

    # Vérifier s'il y a des œuvres dans la base
    oeuvre_count = Oeuvre.objects.count()
    print(f"📊 Nombre total d'œuvres dans la base: {oeuvre_count}")
    
    if oeuvre_count == 0:
        print("❌ Base de données vide - aucune œuvre disponible")
        return []

    lowered_keywords = [k.lower() for k in keywords]
    candidates = []
    qs = Oeuvre.objects.all()
    
    print(f"🔍 Recherche parmi {qs.count()} œuvres avec mots-clés: {lowered_keywords}")
    
    for o in qs:
        # Créer un texte de recherche plus complet
        search_fields = [
            getattr(o, 'nom', ''),
            getattr(o, 'description', ''),
            getattr(o, 'categorie', ''),
            getattr(o, 'methode_creation', '')
        ]
        haystack = " ".join(filter(None, search_fields)).lower()
        
        score = 0
        matched_keywords = []
        
        for kw in lowered_keywords:
            if kw in haystack:
                score += 1
                matched_keywords.append(kw)
        
        if score > 0:
            candidates.append({
                'id': getattr(o, 'idOeuvres', None), 
                'nom': getattr(o, 'nom', ''), 
                'score': score,
                'matched_keywords': matched_keywords
            })

    if not candidates:
        print("❌ Aucune œuvre ne correspond aux critères de recherche")
        print("🔄 Tentative de recherche élargie...")
        
        # Recherche élargie : mots-clés partiels
        for o in qs:
            search_fields = [
                getattr(o, 'nom', ''),
                getattr(o, 'description', ''),
                getattr(o, 'categorie', ''),
            ]
            haystack = " ".join(filter(None, search_fields)).lower()
            
            score = 0
            matched_keywords = []
            
            for kw in lowered_keywords:
                # Recherche partielle pour chaque mot-clé
                for field in search_fields:
                    if field and kw in field.lower():
                        score += 0.5
                        matched_keywords.append(f"{kw}(partiel)")
                        break
            
            if score > 0:
                candidates.append({
                    'id': getattr(o, 'idOeuvres', None), 
                    'nom': getattr(o, 'nom', ''), 
                    'score': score,
                    'matched_keywords': matched_keywords
                })

    if not candidates:
        print("❌ Même la recherche élargie n'a rien trouvé")
        print("🔄 Fallback: œuvres aléatoires")
        try:
            random_oeuvres = Oeuvre.objects.order_by('?')[:limit]
            fallback_candidates = []
            for o in random_oeuvres:
                fallback_candidates.append({
                    'id': getattr(o, 'idOeuvres', None),
                    'nom': getattr(o, 'nom', ''),
                    'score': 0.1,
                    'matched_keywords': ['fallback-aléatoire']
                })
            print(f"✅ {len(fallback_candidates)} œuvres aléatoires sélectionnées")
            return fallback_candidates
        except Exception as e:
            print(f"❌ Erreur fallback aléatoire: {e}")
            return []

    # Normaliser les scores
    max_score = max(c['score'] for c in candidates) or 1
    for c in candidates:
        c['score'] = round(c['score'] / max_score, 3)
        # Supprimer le champ matched_keywords pour le format final
        if 'matched_keywords' in c:
            del c['matched_keywords']
    
    candidates.sort(key=lambda x: x['score'], reverse=True)
    result = candidates[:limit]
    
    print(f"✅ {len(result)} suggestions retenues après tri")
    for candidate in result:
        print(f"   - {candidate['nom']} (score: {candidate['score']})")
    
    return result

def generate_recommended_from_data(data: Dict[str, Any], max_results: int = 6) -> Tuple[List[Dict[str, Any]], str]:
    """
    Version robuste avec diagnostic complet
    """
    title = data.get('titre') or data.get('title') or ''
    description = data.get('description') or ''
    type_ = data.get('type') or ''
    lieu = data.get('lieu') or ''
    oeuvres_titles = data.get('oeuvres_titles') or ''

    print(f"🔍 Traitement IA démarré:")
    print(f"   Titre: '{title}'")
    print(f"   Description: '{description}'")
    print(f"   Type: '{type_}'")
    print(f"   Lieu: '{lieu}'")

    # Extraction de mots-clés de base
    full_text = " ".join([title, description, type_ or '', lieu or ''])
    keywords = _simple_keyword_extraction(full_text, top_n=10)
    
    print(f"🔑 Mots-clés extraits: {keywords}")
    
    # Si pas assez de mots-clés, en ajouter basés sur le type d'événement
    if len(keywords) < 3:
        event_type_keywords = {
            'exposition': ['art', 'peinture', 'tableau', 'exposition', 'galerie'],
            'concert': ['musique', 'concert', 'son', 'audio', 'instrument'],
            'conférence': ['conférence', 'discussion', 'présentation', 'rencontre'],
            'festival': ['festival', 'célébration', 'événement', 'culture'],
            'spectacle': ['spectacle', 'théâtre', 'danse', 'performance'],
        }
        
        additional_keywords = []
        if type_:
            type_lower = type_.lower()
            for event_type, words in event_type_keywords.items():
                if event_type in type_lower:
                    additional_keywords.extend(words)
        
        if additional_keywords:
            keywords.extend(additional_keywords)
            print(f"➕ Mots-clés supplémentaires basés sur le type: {additional_keywords}")

    suggestions = _match_oeuvres_by_keywords(keywords, limit=max_results)
    
    # Fallback final si toujours rien
    if not suggestions:
        print("🔄 Fallback final: œuvres les plus récentes")
        try:
            from core.models import Oeuvre
            recent_oeuvres = Oeuvre.objects.order_by('-date_creation')[:max_results]
            suggestions = [
                {'id': o.idOeuvres, 'nom': o.nom, 'score': 0.05}
                for o in recent_oeuvres
            ]
            print(f"✅ {len(suggestions)} œuvres récentes sélectionnées")
        except Exception as e:
            print(f"❌ Erreur fallback final: {e}")
            suggestions = []

    version = "enhanced-algorithm-v2"
    return suggestions, version

def generate_recommended_oeuvres(event, max_results: int = 6) -> Tuple[List[Dict[str, Any]], str]:
    """
    Même logique que generate_recommended_from_data mais prend un objet Event.
    """
    try:
        oeuvres_titles = ', '.join([o.nom for o in event.oeuvres.all()[:5]]) if hasattr(event, 'oeuvres') and event.oeuvres.exists() else 'Aucune'
        data = {
            'titre': getattr(event, 'titre', ''),
            'description': getattr(event, 'description', ''),
            'type': getattr(event, 'type', ''),
            'lieu': getattr(event, 'lieu', ''),
            'oeuvres_titles': oeuvres_titles
        }
    except Exception as e:
        print(f"❌ Erreur préparation données événement: {e}")
        data = {'titre': '', 'description': '', 'type': '', 'lieu': '', 'oeuvres_titles': ''}

    return generate_recommended_from_data(data, max_results=max_results)