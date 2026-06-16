import time

from bridge import (
    salvar_dashboard,
    salvar_trade,
    ler_state,
    ler_estrategia
)

from data import pegar_dados
from strategy import calcular_rsi
from simulator import Simulador
from ia_pro import detectar_tendencia, detectar_lateralizacao, score_entrada

sim = Simulador(1000)

print("🤖 ROBÔ INICIADO")


def get_cfg():
    data = ler_estrategia()
    return data[data["modo"]]


while True:

    state = ler_state()
    if not state["run"]:
        time.sleep(1)
        continue

    cfg = get_cfg()

    df = pegar_dados("BTCUSDT")
    if df is None or len(df) == 0:
        time.sleep(1)
        continue

    preco = float(df["close"].iloc[-1])
    rsi = float(calcular_rsi(df))

    tendencia = detectar_tendencia(df)
    lateral = detectar_lateralizacao(df)

    lucro = 0
    if sim.btc > 0:
        lucro = (preco - sim.preco_compra) / sim.preco_compra * 100

    score = score_entrada(rsi, tendencia, lateral, df)

    entrar = (
        score >= cfg["score_min"] and
        cfg["rsi_min"] < rsi < cfg["rsi_max"] and
        not lateral
    )

    salvar_dashboard({
        "preco": preco,
        "rsi": rsi,
        "lucro": lucro,
        "posicao": sim.btc
    })

    print(f"{preco:.2f} | RSI {rsi:.2f} | SCORE {score}")

    # =========================
    # COMPRA
    # =========================
    if sim.btc == 0 and entrar:
        sim.comprar(preco, 100)
        salvar_trade("BUY", preco)

    # =========================
    # VENDA
    # =========================
    if sim.btc > 0:

        if lucro >= 1 or lucro <= -0.5:
            sim.vender(preco)
            salvar_trade("SELL", preco, lucro)

    time.sleep(1)