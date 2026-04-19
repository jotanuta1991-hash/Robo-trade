import pandas as pd
from sklearn.ensemble import RandomForestClassifier

modelo = RandomForestClassifier()

def treinar_modelo(df):
    df["retorno"] = df["close"].pct_change()
    df["alvo"] = (df["retorno"] > 0).astype(int)

    df = df.dropna()

    X = df[["close"]]
    y = df["alvo"]

    modelo.fit(X, y)

def prever(df):
    ultimo = df[["close"]].iloc[-1:]
    return modelo.predict(ultimo)[0]