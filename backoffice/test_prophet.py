from prophet import Prophet
import pandas as pd

# Données de test simples
df = pd.DataFrame({
    'ds': pd.date_range('2023-01-01', periods=100),
    'y': [x + (x % 10) for x in range(100)]
})

# Modèle Prophet
model = Prophet()
model.fit(df)

future = model.make_future_dataframe(periods=30)
forecast = model.predict(future)

print(forecast[['ds', 'yhat']].tail())
print("✅ Prophet fonctionne avec cmdstanpy !")
