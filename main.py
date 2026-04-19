import time

from config import *
from data import pegar_dados
from strategy import calcular_rsi
from simulator import Simulador
from dashboard import atualizar
from trades import salvar_trade

from ia_pro import detectar_tendencia, detectar_lateralizacao, score_entrada


sim = Simulador(SALDO_INICIAL)

print("🤖 ROBÔ INICIADO...")


while True:

    df = pegar_dados(SYMBOL)

    if df is None or len(df) == 0:
        time.sleep(TEMPO_ESPERA)
        continue

    preco = float(df["close"].iloc[-1])
    rsi = float(calcular_rsi(df))

    tendencia = detectar_tendencia(df)
    lateral = detectar_lateralizacao(df)

    # lucro sempre correto
    lucro = 0.0
    if sim.btc > 0:
        lucro = (preco - sim.preco_compra) / sim.preco_compra * 100

    # SUA IA (mantida igual)
    score = score_entrada(rsi, tendencia, lateral, df)

    entrar = (
    score >= -20 and
    40 < rsi < 65 and
    tendencia != "BAIXA"
)

    print(f"Preço: {preco:.2f} | RSI: {rsi:.2f} | Score: {score}")

    atualizar({
        "preco": preco,
        "rsi": rsi,
        "lucro": lucro,
        "posicao": float(sim.btc)
    })

    # =========================
    # 🟢 COMPRA (igual ao seu)
    # =========================
    if sim.btc == 0 and entrar:
        print("🟢 ENTRANDO NA COMPRA...")
        sim.comprar(preco, VALOR_POR_TRADE)

    # =========================
    # 🔴 VENDA (SÓ CORRIGIDO PRA FUNCIONAR)
    # =========================
    if sim.btc > 0:

        print(f"📊 Lucro atual: {lucro:.2f}%")

        vender = False
        motivo = ""

        # TAKE PROFIT
        if lucro >= TAKE_PROFIT:
            vender = True
            motivo = "TAKE PROFIT"

        # STOP LOSS
        elif lucro <= STOP_LOSS:
            vender = True
            motivo = "STOP LOSS"

        # AUTO STOP
        elif lucro >= AUTO_STOP_LUCRO:
            vender = True
            motivo = "AUTO STOP"

        # REVERSÃO (sua lógica mantida)
        elif tendencia == "BAIXA" and rsi < 50:
            vender = True
            motivo = "REVERSÃO"

        # RSI extremo
        elif rsi > 78:
            vender = True
            motivo = "RSI EXTREMO"

        if vender:
            print(f"🔴 VENDA: {motivo}")
            salvar_trade(sim.preco_compra, preco, lucro)
            sim.vender(preco)

    time.sleep(TEMPO_ESPERA)