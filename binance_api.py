from binance.client import Client

API_KEY = "fGpHxbAHqtcM5K1QyHwh73YNbR3gsbngo5XtELCNMMPC81Egs536iHe4jsuxz27N"
API_SECRET = "kxl06G4AKq4rMDW5EBpifK8BuzRyenbtzzO2BcWxBKSz9z5eeKlYpl8XNEwAaqNG"

client = Client(API_KEY, API_SECRET)

# SE FOR TESTNET
client.API_URL = 'https://testnet.binance.vision/api'


def comprar(valor_usdt):
    order = client.order_market_buy(
        symbol='BTCUSDT',
        quoteOrderQty=valor_usdt
    )
    return order


def vender(qtd_btc):
    order = client.order_market_sell(
        symbol='BTCUSDT',
        quantity=qtd_btc
    )
    return order