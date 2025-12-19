# core/check_db.py
from core.models import Oeuvre

def check_database():
    """Vérifie l'état de la base de données"""
    oeuvre_count = Oeuvre.objects.count()
    print(f"📊 Nombre d'œuvres dans la base: {oeuvre_count}")
    
    if oeuvre_count > 0:
        print("🎨 Exemples d'œuvres:")
        for oeuvre in Oeuvre.objects.all()[:5]:
            print(f"   - {oeuvre.nom} (ID: {oeuvre.idOeuvres})")
            print(f"     Catégorie: {oeuvre.categorie}")
            print(f"     Description: {oeuvre.description[:100] if oeuvre.description else 'Aucune'}")
    else:
        print("❌ Aucune œuvre dans la base de données!")
    
    return oeuvre_count

# Pour l'exécuter:
# python manage.py shell
# from core.check_db import check_database; check_database()