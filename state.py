from state import *
import threading
import main
# ==========================================
# IMPORTS
# ==========================================
import tkinter as tk
import threading
import time
import requests
import random

# ==========================================
# ESTADO
# ==========================================
saldo = 1000.0
btc = 0.0
preco = 0.0

modo = "SCALP"
perfil = "MODERADO"
auto = False

historico_precos = []
historico_texto = []
operacoes = []

# ==========================================
# CONFIGS
# ==========================================
RSI_COMPRA = 30
RSI_VENDA = 70
TAKE_PROFIT = 1.0
STOP_LOSS = -1.0
ENTRADA = 10
COOLDOWN = 10
MAX_OPERACOES = 5
TRAILING = 0.5
META_DIARIA = 5

# ==========================================
# PREÇO BTC
# ==========================================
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

# ==========================================
# CÁLCULOS
# ==========================================
def total():
    return saldo + btc * preco

def lucro():
    return total() - 1000

# ==========================================
# ROBÔ
# ==========================================
def robo():
    global saldo, btc
    ultimo = 0

    while True:
        if not auto:
            time.sleep(1)
            continue

        get_price()

        if ultimo == 0:
            ultimo = preco

        if preco < ultimo * 0.999 and saldo >= 50:
            valor = 50
            btc += valor / preco
            saldo -= valor

            historico_texto.append(f"🟢 COMPRA ${preco:.2f}")
            operacoes.append(f"BUY @ ${preco:.2f}")
            ultimo = preco

        elif btc > 0 and preco > ultimo * 1.001:
            saldo += btc * preco
            btc = 0

            historico_texto.append(f"🔴 VENDA ${preco:.2f}")
            operacoes.append(f"SELL @ ${preco:.2f}")
            ultimo = preco

        time.sleep(1)

# ==========================================
# AÇÕES
# ==========================================
def comprar():
    global saldo, btc
    get_price()

    if saldo >= 50:
        btc += 50 / preco
        saldo -= 50
        historico_texto.append(f"🟢 COMPRA MANUAL ${preco:.2f}")
        operacoes.append(f"BUY MANUAL @ ${preco:.2f}")

def vender():
    global saldo, btc
    get_price()

    if btc > 0:
        saldo += btc * preco
        btc = 0
        historico_texto.append(f"🔴 VENDA MANUAL ${preco:.2f}")
        operacoes.append(f"SELL MANUAL @ ${preco:.2f}")

def toggle_auto():
    global auto
    auto = not auto

def set_modo(m):
    global modo
    modo = m
    historico_texto.append(f"⚙️ MODO {m}")

# ==========================================
# PERFIS INTELIGENTES + LED
# ==========================================
def aplicar_perfil(p):
    global perfil, RSI_COMPRA, RSI_VENDA, TAKE_PROFIT, STOP_LOSS, ENTRADA

    perfil = p

    if p == "CONSERVADOR":
        RSI_COMPRA = 25
        RSI_VENDA = 75
        TAKE_PROFIT = 0.8
        STOP_LOSS = -0.5
        ENTRADA = 20

        led_conservador.config(bg="green")
        led_moderado.config(bg="gray")
        led_agressivo.config(bg="gray")

    elif p == "MODERADO":
        RSI_COMPRA = 30
        RSI_VENDA = 70
        TAKE_PROFIT = 1.0
        STOP_LOSS = -1.0
        ENTRADA = 10

        led_conservador.config(bg="gray")
        led_moderado.config(bg="yellow")
        led_agressivo.config(bg="gray")

    elif p == "AGRESSIVO":
        RSI_COMPRA = 35
        RSI_VENDA = 65
        TAKE_PROFIT = 1.5
        STOP_LOSS = -2.0
        ENTRADA = 5

        led_conservador.config(bg="gray")
        led_moderado.config(bg="gray")
        led_agressivo.config(bg="red")

    historico_texto.append(f"⚙️ PERFIL ATIVADO: {p}")

def set_perfil(p):
    aplicar_perfil(p)

# ==========================================
# UPDATE UI
# ==========================================
def update_ui():
    get_price()

    historico_precos.append(preco)
    if len(historico_precos) > 40:
        historico_precos.pop(0)

    lbl_price.config(text=f"BTC: ${preco:.2f}")
    lbl_saldo.config(text=f"Saldo: ${saldo:.2f}")
    lbl_btc.config(text=f"BTC: {btc:.6f}")
    lbl_total.config(text=f"Total: ${total():.2f}")

    pct = (lucro() / 1000) * 100
    lbl_lucro.config(text=f"Lucro Total: ${lucro():.2f} | {pct:.2f}%")

    info_label.config(
        text=f"Var: {random.uniform(0,0.020):.3f}% | "
             f"Ação: {'AUTO' if auto else 'NEUTRO'} | "
             f"Estratégia: {modo} | Perfil: {perfil}"
    )

    trend_status.config(text="⛶ TREND: ESPERA ○")
    scalp_status.config(text="↯ SCALP: ATIVA ⦿")
    reversal_status.config(text="⇄ REVERSAL: ESPERA ○")

    hist_precos_text.delete("1.0", tk.END)
    for p in historico_precos[-10:]:
        hist_precos_text.insert(tk.END, f"${p:.2f}\n")

    hist_ops_text.delete("1.0", tk.END)
    for h in historico_texto[-20:]:
        hist_ops_text.insert(tk.END, h + "\n")

    ops_text.delete("1.0", tk.END)
    for o in operacoes[-30:]:
        ops_text.insert(tk.END, o + "\n")

    root.after(1000, update_ui)

# ==========================================
# JANELA
# ==========================================
root = tk.Tk()
root.title("Robo Trading Simulator")
root.geometry("900x1050")
root.configure(bg="#f0f0f0")

# ==========================================
# TOPO
# ==========================================
titulo = tk.Label(root, text="🤖 Robo Trading Simulator",
                  font=("Arial", 20, "bold"), bg="#f0f0f0")
titulo.pack(pady=10)

lbl_price = tk.Label(root, text="BTC: --", font=("Arial", 18, "bold"), bg="#f0f0f0")
lbl_price.pack()

lbl_saldo = tk.Label(root, text="", bg="#f0f0f0")
lbl_saldo.pack()

lbl_btc = tk.Label(root, text="", bg="#f0f0f0")
lbl_btc.pack()

lbl_total = tk.Label(root, text="", bg="#f0f0f0")
lbl_total.pack()

lbl_lucro = tk.Label(root, text="", bg="#f0f0f0")
lbl_lucro.pack(pady=5)

info_label = tk.Label(root, text="", font=("Arial", 10), bg="#f0f0f0")
info_label.pack()

# ==========================================
# STATUS
# ==========================================
status_frame = tk.Frame(root, bg="white", bd=1, relief="solid")
status_frame.pack(fill="x", padx=15, pady=10)

trend_status = tk.Label(status_frame, text="", bg="white")
trend_status.pack()

scalp_status = tk.Label(status_frame, text="", bg="white")
scalp_status.pack()

reversal_status = tk.Label(status_frame, text="", bg="white")
reversal_status.pack()

# ==========================================
# BOTÕES
# ==========================================
btn_frame = tk.Frame(root, bg="#f0f0f0")
btn_frame.pack(pady=10)

tk.Button(btn_frame, text="🟢 COMPRAR", bg="green", fg="white",
          width=15, command=comprar).grid(row=0, column=0, padx=5)

tk.Button(btn_frame, text="🔴 VENDER", bg="red", fg="white",
          width=15, command=vender).grid(row=0, column=1, padx=5)

tk.Button(btn_frame, text="🤖 AUTO", bg="blue", fg="white",
          width=15, command=toggle_auto).grid(row=0, column=2, padx=5)

# ==========================================
# CONFIG + PERFIL LADO A LADO (NOVO)
# ==========================================
config_container = tk.Frame(root, bg="#f0f0f0")
config_container.pack(fill="x", padx=15, pady=10)

# CONFIGURAÇÕES
config_frame = tk.LabelFrame(config_container, text="⚙ CONFIGURAÇÕES",
                              bg="#f0f0f0", padx=10, pady=10)
config_frame.pack(side="left", fill="both", expand=True, padx=5)

configs = [
    ("RSI Compra", RSI_COMPRA),
    ("RSI Venda", RSI_VENDA),
    ("Take Profit %", TAKE_PROFIT),
    ("Stop Loss %", STOP_LOSS),
    ("Entrada $", ENTRADA),
    ("Cooldown", COOLDOWN),
    ("Max Operações", MAX_OPERACOES),
    ("Trailing %", TRAILING),
    ("Meta Diária", META_DIARIA),
]

entries = []

for i, (nome, valor) in enumerate(configs):
    tk.Label(config_frame, text=nome, bg="#f0f0f0").grid(row=i//3, column=(i%3)*2, sticky="w")

    entry = tk.Entry(config_frame, width=10)
    entry.insert(0, str(valor))
    entry.grid(row=i//3, column=(i%3)*2+1, padx=5, pady=5)

    entries.append(entry)

# PERFIS (AO LADO)
perfil_frame = tk.Frame(config_container, bg="#f0f0f0")
perfil_frame.pack(side="right", fill="both", expand=True, padx=5)

tk.Label(perfil_frame, text="🧠 PERFIS DO ROBÔ",
         bg="#f0f0f0", font=("Arial", 12, "bold")).pack()

btns = tk.Frame(perfil_frame, bg="#f0f0f0")
btns.pack()

tk.Button(btns, text="🟢 CONSERVADOR", width=18,
          command=lambda: set_perfil("CONSERVADOR")).grid(row=0, column=0)

tk.Button(btns, text="🟡 MODERADO", width=18,
          command=lambda: set_perfil("MODERADO")).grid(row=0, column=1)

tk.Button(btns, text="🔴 AGRESSIVO", width=18,
          command=lambda: set_perfil("AGRESSIVO")).grid(row=0, column=2)

leds = tk.Frame(perfil_frame, bg="#f0f0f0")
leds.pack()

led_conservador = tk.Label(leds, text="● CONSERVADOR", bg="gray", width=15)
led_conservador.grid(row=0, column=0)

led_moderado = tk.Label(leds, text="● MODERADO", bg="yellow", width=15)
led_moderado.grid(row=0, column=1)

led_agressivo = tk.Label(leds, text="● AGRESSIVO", bg="gray", width=15)
led_agressivo.grid(row=0, column=2)

# ==========================================
# HISTÓRICO PREÇOS
# ==========================================
hist_precos_frame = tk.Frame(root, bg="#f0f0f0")
hist_precos_frame.pack(fill="x", padx=15, pady=10)

tk.Label(hist_precos_frame, text="🕘 Histórico de Preços",
         bg="#f0f0f0", font=("Arial", 10, "bold")).pack()

hist_precos_text = tk.Text(hist_precos_frame, height=4)
hist_precos_text.pack(fill="x")

# ==========================================
# ÁREA INFERIOR
# ==========================================
bottom_frame = tk.Frame(root, bg="#f0f0f0")
bottom_frame.pack(fill="both", expand=True, padx=15, pady=10)

historico_frame = tk.Frame(bottom_frame, bg="#f0f0f0")
historico_frame.pack(side="left", fill="both", expand=True, padx=5)

tk.Label(historico_frame, text="📜 Histórico de Eventos",
         bg="#f0f0f0", font=("Arial", 12, "bold")).pack()

hist_ops_text = tk.Text(historico_frame)
hist_ops_text.pack(fill="both", expand=True)

operacoes_frame = tk.Frame(bottom_frame, bg="#f0f0f0")
operacoes_frame.pack(side="right", fill="both", expand=True, padx=5)

tk.Label(operacoes_frame, text="💰 OPERAÇÕES",
         bg="#f0f0f0", font=("Arial", 12, "bold")).pack()

ops_text = tk.Text(operacoes_frame)
ops_text.pack(fill="both", expand=True)

# ==========================================
# START
# ==========================================
threading.Thread(target=robo, daemon=True).start()
update_ui()
root.mainloop()