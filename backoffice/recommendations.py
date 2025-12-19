from collections import Counter, defaultdict
from core.models import Commande, Oeuvre

def recommander_oeuvres_par_cooccurrence(oeuvre_id, limit=5):
    """
    Retourne une liste d'ids et titres recommandés basés sur co-occurence.
    """
    try:
        oeuvre = Oeuvre.objects.get(idOeuvres=oeuvre_id)
    except Oeuvre.DoesNotExist:
        return []

    commandes = Commande.objects.filter(oeuvres=oeuvre)
    counter = Counter()
    for c in commandes:
        for o in c.oeuvres.exclude(idOeuvres=oeuvre_id):
            counter[o.idOeuvres] += 1

    most_common = counter.most_common(limit)
    results = []
    for oid, score in most_common:
        o = Oeuvre.objects.filter(idOeuvres=oid).first()
        if o:
            results.append({"id": o.idOeuvres, "nom": o.nom, "score": score})
    return results

def recommandations_globales_populaires(limit=10):
    """
    Œuvres les plus commandées (top-N)
    """
    qs = Oeuvre.objects.all()
    counts = []
    for o in qs:
        counts.append((o.idOeuvres, o.nom, o.commandes.count()))
    counts.sort(key=lambda x: x[2], reverse=True)
    return [{"id": i, "nom": n, "score": s} for i,n,s in counts[:limit]]
