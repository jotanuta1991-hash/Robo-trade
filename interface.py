import tkinter as tk
import requests
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

from binance_api import comprar as comprar_binance, vender as vender_binance

# =========================
# CONFIG
# =========================
usar_api = False

saldo = 1000.0
btc = 0.0
preco = 0.0
preco_compra = 0.0

modo_auto = False
preco_anterior = 0.0

historico_precos = []

lucro_total = 0.0
ultima_compra = 0.0
ultima_venda = 0.0

# =========================
# UI UPDATE
# =========================
def atualizar_tela():
    label_saldo.config(text=f"Saldo: {saldo:.2f}")
    label_btc.config(text=f"BTC: {btc:.6f}")
    label_total.config(text=f"Total: {saldo + btc * preco:.2f}")
    label_lucro.config(text=f"Lucro Total: {lucro_total:.2f}")

# =========================
# LOGS
# =========================
def log_trade(msg):
    caixa_trade.insert(tk.END, msg + "\n")
    caixa_trade.see(tk.END)

def log_preco(msg):
    caixa_preco.insert(tk.END, msg + "\n")
    caixa_preco.see(tk.END)

# =========================
# PREÇO
# =========================
def atualizar_preco():
    global preco

    try:
        data = requests.get(
            "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"
        ).json()

        preco = float(data["price"])
        label_preco.config(text=f"BTC: {preco:.2f}")

        historico_precos.append(preco)
        if len(historico_precos) > 80:
            historico_precos.pop(0)

        atualizar_grafico()
        log_preco(str(preco))

    except:
        label_preco.config(text="Erro preço")

    estrategia_auto()
    verificar_venda()

    atualizar_tela()
    janela.after(2000, atualizar_preco)

# =========================
# GRÁFICO
# =========================
def atualizar_grafico():
    ax.clear()
    ax.plot(historico_precos)
    ax.set_title("BTC Price (Live)")
    canvas.draw()

# =========================
# AUTO COMPRA
# =========================
def estrategia_auto():
    global preco_anterior

    if not modo_auto:
        return

    if btc == 0 and preco_anterior > 0:

        variacao = (preco - preco_anterior) / preco_anterior

        if variacao < -0.0005:
            comprar()
            log_trade("🟢 AUTO COMPRA")

        elif variacao > 0 and preco > preco_anterior:
            comprar()
            log_trade("🟢 AUTO REVERSÃO")

    preco_anterior = preco

# =========================
# VENDA (SCALP 0.01)
# =========================
def verificar_venda():
    global lucro_total, ultima_venda

    if btc > 0:

        lucro = (preco - preco_compra) * btc

        if lucro >= 0.01:
            vender()
            lucro_total += lucro
            ultima_venda = preco

            log_trade(f"⚡ SCALP +{lucro:.4f}")

# =========================
# COMPRA
# =========================
def comprar():
    global saldo, btc, preco_compra, ultima_compra

    valor = saldo * 0.20

    if saldo >= valor:

        btc += valor / preco
        saldo -= valor
        preco_compra = preco
        ultima_compra = preco

        log_trade(f"🟢 COMPRA {preco:.2f}")

        atualizar_tela()

# =========================
# VENDA
# =========================
def vender():
    global saldo, btc, preco_compra, ultima_venda

    if btc > 0:

        saldo += btc * preco
        btc = 0
        preco_compra = 0
        ultima_venda = preco

        log_trade(f"🔴 VENDA {preco:.2f}")

        atualizar_tela()

# =========================
# AUTO
# =========================
def toggle_auto():
    global modo_auto
    modo_auto = not modo_auto
    log_trade("🤖 AUTO ON" if modo_auto else "⛔ AUTO OFF")

# =========================
# INTERFACE
# =========================
janela = tk.Tk()
janela.title("🤖 Robo Trading Simulator")
janela.geometry("600x850")

tk.Label(janela, text="🤖 Robo Trading Simulator", font=("Arial", 16, "bold")).pack()

label_preco = tk.Label(janela, text="BTC")
label_preco.pack()

label_saldo = tk.Label(janela, text="Saldo: 1000")
label_saldo.pack()

label_btc = tk.Label(janela, text="BTC: 0")
label_btc.pack()

label_total = tk.Label(janela, text="Total: 1000")
label_total.pack()

label_lucro = tk.Label(janela, text="Lucro Total: 0")
label_lucro.pack()

# BOTÕES
frame = tk.Frame(janela)
frame.pack(pady=10)

tk.Button(frame, text="🟢 COMPRAR", bg="green", fg="white", command=comprar).grid(row=0, column=0)
tk.Button(frame, text="🔴 VENDER", bg="red", fg="white", command=vender).grid(row=0, column=1)
tk.Button(frame, text="🤖 AUTO", bg="blue", fg="white", command=toggle_auto).grid(row=0, column=2)

# GRÁFICO
fig, ax = plt.subplots()
canvas = FigureCanvasTkAgg(fig, master=janela)
canvas.get_tk_widget().pack()

# LOGS
tk.Label(janela, text="📊 Preços").pack()
caixa_preco = tk.Text(janela, height=8)
caixa_preco.pack()

tk.Label(janela, text="💰 Trades").pack()
caixa_trade = tk.Text(janela, height=10)
caixa_trade.pack()

# START
atualizar_preco()
janela.mainloop()