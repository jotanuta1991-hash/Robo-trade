from binance.client import Client

# ⚠️ USE TESTNET PRIMEIRO
API_KEY = "fT2V0PN1AF75fK8kug16ipbKgCloxuFaqS3HP7ewHHHUnSujr5Q4PKg0CggG1byl"
API_SECRET = "tc5mKdWEIin7el7ffocD2coMTkdajFFMObKtmeVKSrWlsafXTp2TzbkHuiNUb9Vo"

client = Client(API_KEY, API_SECRET)

# =========================
# PREÇO
# =========================
def get_price(symbol="BTCUSDT"):
    ticker = client.get_symbol_ticker(symbol=symbol)
    return float(ticker["price"])


# =========================
# COMPRA A MERCADO
# =========================
def buy_market(symbol, usdt_amount):
    price = get_price(symbol)
    qty = round(usdt_amount / price, 6)

    order = client.order_market_buy(
        symbol=symbol,
        quantity=qty
    )

    return order, price, qty


# =========================
# VENDA A MERCADO
# =========================
def sell_market(symbol, qty):
    order = client.order_market_sell(
        symbol=symbol,
        quantity=qty
    )

    return order