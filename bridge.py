import json
import os

DASHBOARD = "dashboard.json"
TRADES = "trades.json"
STATE = "state.json"
STRATEGY = "estrategia.json"


# =========================
# DASHBOARD
# =========================
def salvar_dashboard(data):
    with open(DASHBOARD, "w") as f:
        json.dump(data, f)


def ler_dashboard():
    try:
        with open(DASHBOARD, "r") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else None
    except:
        return None


# =========================
# TRADES (HISTÓRICO REAL)
# =========================
def salvar_trade(tipo, preco, lucro=0):
    trade = {
        "tipo": tipo,
        "preco": float(preco),
        "lucro": float(lucro)
    }

    trades = ler_trades()
    trades.append(trade)

    with open(TRADES, "w") as f:
        json.dump(trades, f, indent=4)


def ler_trades():
    if not os.path.exists(TRADES):
        return []

    try:
        with open(TRADES, "r") as f:
            return json.load(f)
    except:
        return []


# =========================
# STATE
# =========================
def ler_state():
    try:
        with open(STATE, "r") as f:
            return json.load(f)
    except:
        return {"run": True}


def salvar_state(data):
    with open(STATE, "w") as f:
        json.dump(data, f)


# =========================
# STRATEGY
# =========================
def ler_estrategia():
    with open(STRATEGY, "r") as f:
        return json.load(f)


def salvar_estrategia(data):
    with open(STRATEGY, "w") as f:
        json.dump(data, f, indent=4)