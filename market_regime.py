import numpy as np


def detectar_regime(df):

    close = df["close"]

    ema9 = close.ewm(span=9).mean().iloc[-1]
    ema21 = close.ewm(span=21).mean().iloc[-1]

    # volatilidade mais estável
    volatilidade = close.pct_change().rolling(20).std().iloc[-1]

    # força da tendência (IMPORTANTE)
    tendencia_forca = abs(ema9 - ema21)

    # =========================
    # LATERAL MAIS PRECISA
    # =========================
    if volatilidade < 0.0013 and tendencia_forca < 0.2:
        return "LATERAL"

    # =========================
    # FILTRO DE TENDÊNCIA FRACA
    # =========================
    if tendencia_forca < 0.15:
        return "NEUTRO"

    # =========================
    # TENDÊNCIA DE ALTA
    # =========================
    if ema9 > ema21 and volatilidade > 0.001:
        return "ALTA"

    # =========================
    # TENDÊNCIA DE BAIXA
    # =========================
    if ema9 < ema21 and volatilidade > 0.001:
        return "BAIXA"

    return "NEUTRO"