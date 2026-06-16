from binance_real import pegar_saldo, pegar_preco

try:
    usdt, btc = pegar_saldo()
    preco = pegar_preco()

    print("✅ API CONECTADA")
    print("USDT:", usdt)
    print("BTC:", btc)
    print("Preço BTC:", preco)

except Exception as e:
    print("❌ ERRO NA API")
    print(e)