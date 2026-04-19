import numpy as np

def ema(series, period):
    return series.ewm(span=period, adjust=False).mean()


def detectar_tendencia(df):
    close = df["close"]

    ema9 = ema(close, 9).iloc[-1]
    ema21 = ema(close, 21).iloc[-1]

    if ema9 > ema21:
        return "ALTA"
    elif ema9 < ema21:
        return "BAIXA"
    return "LATERAL"


def detectar_lateralizacao(df):
    volatilidade = df["close"].pct_change().rolling(20).std().iloc[-1]
    return volatilidade < 0.0012


def score_entrada(rsi, tendencia, lateral, df):

    score = 0

    # 🟢 tendência
    if tendencia == "ALTA":
        score += 40
    elif tendencia == "BAIXA":
        score -= 40

    # 🟢 RSI
    if 45 < rsi < 70:
        score += 25
    elif rsi < 35:
        score += 20
    elif rsi > 75:
        score -= 25

    # 🟢 volatilidade
    if not lateral:
        score += 20
    else:
        score -= 20

    # 🟢 momentum simples
    if df["close"].iloc[-1] > df["close"].iloc[-5]:
        score += 15

    return score