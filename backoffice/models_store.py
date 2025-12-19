# backoffice/models_store.py
import os
import joblib

MODEL_DIR = os.path.join(os.path.dirname(__file__), "saved_models")

# créer le dossier s'il n'existe pas
os.makedirs(MODEL_DIR, exist_ok=True)

def save_model(model, filename):
    """Sauvegarde un modèle IA localement (ex : modèle de régression )."""
    path = os.path.join(MODEL_DIR, filename)
    joblib.dump(model, path)
    return path

def load_model(filename):
    """Charge un modèle IA sauvegardé précédemment."""
    path = os.path.join(MODEL_DIR, filename)
    if os.path.exists(path):
        return joblib.load(path)
    return None
