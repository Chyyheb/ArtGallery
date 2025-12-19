import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import IsolationForest
from .models_store import save_model, load_model
from core.models import Commande
import numpy as np
from datetime import datetime

SALES_MODEL_NAME = "sales_linear_v1"


def commandes_to_dataframe():
    qs = Commande.objects.all().values('idCommande', '_dateCommande', 'prixTotal', 'typeCommande')
    if not qs:
        return pd.DataFrame()
    df = pd.DataFrame(list(qs))
    df['_dateCommande'] = pd.to_datetime(df['dateCommande'])
    df['mois'] = df['dateCommande'].dt.month
    df['jour'] = df['dateCommande'].dt.day
    df['annee'] = df['dateCommande'].dt.year
    return df

# ---------- SALES MODEL ----------
def train_sales_model():
    df = commandes_to_dataframe()
    if df.empty:
        return None
    # Features simples : mois et annee (on peut étendre)
    X = df[['annee', 'mois', 'jour']].astype(int)
    y = df['prixTotal'].astype(float)
    model = LinearRegression()
    model.fit(X, y)
    save_model(model, SALES_MODEL_NAME)
    return model

def load_or_train_sales_model():
    model = load_model(SALES_MODEL_NAME)
    if model is None:
        model = train_sales_model()
    return model

def predict_sales(date_obj: datetime):
    """
    date_obj: datetime or date -> prédiction pour ce jour
    """
    model = load_or_train_sales_model()
    if model is None:
        return None
    X = np.array([[date_obj.year, date_obj.month, date_obj.day]])
    pred = float(model.predict(X)[0])
    return max(0.0, pred)

