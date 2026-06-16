from state import *
import time
import requests

def get_price():
    global preco
    try:
        r = requests.get(
            "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT",
            timeout=3
        )
        preco = float(r.json()["price"])
    except:
        pass


def robo():
    global saldo, btc, ultimo_trade

    ultimo = 0

    while True:
        if not auto:
            time.sleep(1)
            continue

        get_price()

        if preco == 0:
            continue

        if ultimo == 0:
            ultimo = preco

        # COMPRA
        if preco < ultimo * 0.999 and saldo >= 50:
            valor = 50
            btc += valor / preco
            saldo -= valor

            historico_texto.append(f"🟢 COMPRA {preco:.2f}")
            operacoes.append(f"BUY {preco:.2f}")

            ultimo_trade = time.time()
            ultimo = preco

        # VENDA
        elif btc > 0 and preco > ultimo * 1.001:
            saldo += btc * preco
            btc = 0

            historico_texto.append(f"🔴 VENDA {preco:.2f}")
            operacoes.append(f"SELL {preco:.2f}")

            ultimo_trade = time.time()
            ultimo = preco

        time.sleep(1)