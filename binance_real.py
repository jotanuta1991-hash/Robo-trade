from binance.client import Client
from dotenv import load_dotenv

import os

load_dotenv()

API_KEY = os.getenv("BINANCE_API_KEY")
API_SECRET = os.getenv("BINANCE_API_SECRET")

client = Client(
    API_KEY,
    API_SECRET
)


def pegar_saldo():

    conta = client.get_account()

    usdt = 0
    btc = 0

    for ativo in conta["balances"]:

        if ativo["asset"] == "USDT":
            usdt = float(ativo["free"])

        if ativo["asset"] == "BTC":
            btc = float(ativo["free"])

    return usdt, btc


def pegar_preco():

    preco = client.get_symbol_ticker(
        symbol="BTCUSDT"
    )

    return float(
        preco["price"]
    )