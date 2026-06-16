from binance.client import Client

api_key = "COLE_A_API_KEY_AQUI"
api_secret = "COLE_A_SECRET_AQUI"

client = Client(api_key, api_secret)
client.API_URL = "https://testnet.binance.vision/api"

try:
    print(client.get_server_time())
    print("✅ CONECTADO")
except Exception as e:
    print("❌ ERRO")
    print(repr(e))