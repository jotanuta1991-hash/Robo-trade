import ta

def calcular_rsi(df):
    rsi = ta.momentum.RSIIndicator(df["close"], window=14)
    return rsi.rsi().iloc[-1]

def sinal_compra(rsi):
    return rsi < 30