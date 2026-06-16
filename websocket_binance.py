# =========================
# WEBSOCKET BINANCE
# TEMPO REAL
# ESTÁVEL WINDOWS + TESTNET
# =========================

import asyncio
import json
import websockets

# =========================
# LISTA GLOBAL DE PREÇOS
# =========================

precos = []

# =========================
# ÚLTIMO PREÇO
# =========================

ultimo_preco = 0

# =========================
# SOCKET BINANCE
# =========================

async def socket_binance():

    global ultimo_preco
    global precos

    # STREAM BTCUSDT TEMPO REAL
    url = "wss://stream.binance.com:9443/ws/btcusdt@trade"

    while True:

        try:

            async with websockets.connect(url) as websocket:

                print("✅ WebSocket Binance conectado")

                while True:

                    # RECEBE DADOS
                    data = await websocket.recv()

                    # CONVERTE JSON
                    data = json.loads(data)

                    # PREÇO
                    preco = float(data['p'])

                    ultimo_preco = preco

                    # SALVA
                    precos.append(preco)

                    # LIMITA MEMÓRIA
                    if len(precos) > 500:
                        precos.pop(0)

                    print(f"BTC: {preco}")

        except Exception as e:

            print("❌ Erro WebSocket:", e)

            print("🔄 Reconectando em 5 segundos...")

            await asyncio.sleep(5)

# =========================
# START
# =========================

def start_socket():

    asyncio.run(socket_binance())