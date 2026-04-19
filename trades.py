import json
import os
from datetime import datetime

ARQUIVO = "trades.json"


def salvar_trade(entrada, saida, lucro):

    trade = {
        "entrada": float(entrada),
        "saida": float(saida),
        "lucro": float(lucro),
        "data": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    # 🧠 garante que o arquivo existe e está correto
    if not os.path.exists(ARQUIVO):
        with open(ARQUIVO, "w") as f:
            json.dump([], f)

    try:
        with open(ARQUIVO, "r") as f:
            dados = json.load(f)
    except:
        dados = []

    dados.append(trade)

    with open(ARQUIVO, "w") as f:
        json.dump(dados, f, indent=2)

    print("📊 TRADE SALVO NO JSON")