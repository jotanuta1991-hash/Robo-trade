import tkinter as tk
from tkinter import ttk
import requests

try:
    from binance_real import pegar_saldo as pegar_saldo_real
    from binance_real import client as binance_client
except Exception:
    pegar_saldo_real = None
    binance_client = None

import threading
import time
import json
import os
from datetime import datetime
from decimal import Decimal, ROUND_DOWN

DASHBOARD = "dashboard.json"
TRADES = "trades.json"
ESTRATEGIA = "estrategia.json"
STATE = "state.json"

BG = "#eeeeee"
GREEN = "#00aa00"
RED = "#ff0000"
BLUE = "#0000ff"
PURPLE = "#800080"
GRAY = "#777777"
YELLOW = "#ffd700"
WHITE = "#ffffff"
BLACK = "#000000"

precos = []
historico_precos = []

saldo = 0.0
btc = 0.0
saldo_inicial_real = 0.0
preco_atual = 0.0
preco_compra = 0.0
lucro_total = 0.0
operacoes_hoje = 0
ordem_em_andamento = False
btc_posicao_robo = 0.0
taxa_compra_usdt = 0.0


def padrao_estrategia():
    return {
        "rsi_compra": 30,
        "rsi_venda": 70,
        "take_profit": 1.0,
        "stop_loss": -1.0,
        "entrada": 10,
        "cooldown": 10,
        "max_operacoes": 5,
        "trailing_stop": 0.5,
        "meta_diaria": 5,
        "auto": False,
        "estrategia": "SCALP",
        "perfil": "MODERADO"
    }


def salvar_json(arquivo, dados):
    with open(arquivo, "w", encoding="utf-8") as f:
        json.dump(dados, f, indent=4, ensure_ascii=False)


def ler_json(arquivo, padrao):
    if not os.path.exists(arquivo):
        salvar_json(arquivo, padrao)
        return padrao

    try:
        with open(arquivo, "r", encoding="utf-8") as f:
            dados = json.load(f)

        if isinstance(padrao, dict):
            for chave, valor in padrao.items():
                if chave not in dados:
                    dados[chave] = valor

        return dados

    except:
        salvar_json(arquivo, padrao)
        return padrao


def padrao_state():
    return {
        "run": True,
        "posicao_aberta": False,
        "btc_posicao_robo": 0.0,
        "preco_compra": 0.0,
        "hora_compra": "",
        "taxa_compra_usdt": 0.0
    }


def salvar_state(posicao_aberta=None):
    if posicao_aberta is None:
        posicao_aberta = btc_posicao_robo > 0

    salvar_json(
        STATE,
        {
            "run": True,
            "posicao_aberta": bool(posicao_aberta),
            "btc_posicao_robo": float(btc_posicao_robo),
            "preco_compra": float(preco_compra),
            "taxa_compra_usdt": float(taxa_compra_usdt),
            "hora_compra": datetime.now().strftime("%H:%M:%S") if posicao_aberta else ""
        }
    )


def carregar_state():
    global btc_posicao_robo
    global preco_compra
    global taxa_compra_usdt

    dados = ler_json(
        STATE,
        padrao_state()
    )

    try:
        if dados.get("posicao_aberta", False):
            btc_posicao_robo = float(dados.get("btc_posicao_robo", 0.0))
            preco_compra = float(dados.get("preco_compra", 0.0))
            taxa_compra_usdt = float(dados.get("taxa_compra_usdt", 0.0))
        else:
            btc_posicao_robo = 0.0
            preco_compra = 0.0
            taxa_compra_usdt = 0.0
    except:
        btc_posicao_robo = 0.0
        preco_compra = 0.0
        taxa_compra_usdt = 0.0



def pegar_preco():
    try:
        url = "https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT"
        data = requests.get(url, timeout=5).json()
        return float(data["price"])
    except:
        return 0.0


def calcular_rsi(lista, periodo=21):
    """
    RSI corrigido para painel em tempo real.

    O RSI anterior ficava 0 ou 100 com facilidade porque usava ticks muito curtos.
    Em operação real, pequenas oscilações seguidas faziam o robô interpretar
    sobrevenda/sobrecompra extrema e vender/comprar cedo demais.

    Ajustes:
    - Usa período 21 para ficar menos nervoso.
    - Calcula variações percentuais, não diferença bruta em dólar.
    - Se o mercado quase não mexeu, retorna 50 (neutro).
    - Limita extremos para evitar RSI 0.02 / 98 em micro-oscilações.
    """
    if len(lista) < periodo + 1:
        return 50.0

    janela = lista[-(periodo + 1):]

    ganhos = []
    perdas = []
    movimento_total = 0.0

    for i in range(1, len(janela)):
        anterior = janela[i - 1]
        atual = janela[i]

        if anterior <= 0:
            continue

        # Variação percentual entre os preços.
        variacao = ((atual - anterior) / anterior) * 100
        movimento_total += abs(variacao)

        if variacao > 0:
            ganhos.append(variacao)
            perdas.append(0.0)
        elif variacao < 0:
            ganhos.append(0.0)
            perdas.append(abs(variacao))
        else:
            ganhos.append(0.0)
            perdas.append(0.0)

    if not ganhos or not perdas:
        return 50.0

    # Mercado praticamente parado: evita RSI falso em 0 ou 100.
    if movimento_total < 0.03:
        return 50.0

    media_ganho = sum(ganhos) / len(ganhos)
    media_perda = sum(perdas) / len(perdas)

    if media_ganho == 0 and media_perda == 0:
        return 50.0

    if media_perda == 0:
        return 95.0

    if media_ganho == 0:
        return 5.0

    rs = media_ganho / media_perda
    rsi = 100 - (100 / (1 + rs))

    # Proteção contra extremos causados por micro-variações.
    if rsi > 95:
        return 95.0

    if rsi < 5:
        return 5.0

    return round(rsi, 2)


def calcular_ema(lista, periodo):
    """
    Calcula EMA (média móvel exponencial) usando os preços coletados no painel.
    Não muda o visual do painel; serve apenas como filtro interno de tendência.
    """
    if len(lista) < periodo:
        return 0

    k = 2 / (periodo + 1)
    ema = lista[0]

    for preco in lista[1:]:
        ema = (preco * k) + (ema * (1 - k))

    return ema


def filtro_tendencia_ema(lista):
    """
    Filtro de tendência:
    - EMA9 acima da EMA21 permite compra.
    - Se já tiver EMA200 suficiente, exige EMA9 > EMA21 > EMA200.
    - Se EMA9 < EMA21, bloqueia compra.
    """
    ema9 = calcular_ema(lista, 9)
    ema21 = calcular_ema(lista, 21)
    ema200 = calcular_ema(lista, 200)

    tendencia_alta = False
    tendencia_fraca = False

    if ema9 > 0 and ema21 > 0:
        tendencia_fraca = ema9 < ema21

        if ema200 > 0:
            tendencia_alta = ema9 > ema21 > ema200
        else:
            tendencia_alta = ema9 > ema21

    return ema9, ema21, ema200, tendencia_alta, tendencia_fraca



# =========================================================
# IA DE RSI AUTOMÁTICA
# 50 estratégias internas para o modo AUTO escolher sozinho
# Não muda o visual do painel
# =========================================================

ESTRATEGIAS_RSI_AUTO = [
    {"nome": "RSI-01 Ultra Conservador", "rsi_compra": 18, "rsi_venda": 82, "take": 1.5, "stop": -0.6},
    {"nome": "RSI-02 Muito Conservador", "rsi_compra": 20, "rsi_venda": 80, "take": 1.3, "stop": -0.6},
    {"nome": "RSI-03 Conservador Forte", "rsi_compra": 22, "rsi_venda": 78, "take": 1.2, "stop": -0.5},
    {"nome": "RSI-04 Conservador", "rsi_compra": 24, "rsi_venda": 76, "take": 1.0, "stop": -0.5},
    {"nome": "RSI-05 Conservador Leve", "rsi_compra": 25, "rsi_venda": 75, "take": 0.9, "stop": -0.45},
    {"nome": "RSI-06 Paciência", "rsi_compra": 26, "rsi_venda": 74, "take": 0.9, "stop": -0.45},
    {"nome": "RSI-07 Proteção", "rsi_compra": 27, "rsi_venda": 73, "take": 0.8, "stop": -0.4},
    {"nome": "RSI-08 Defesa", "rsi_compra": 28, "rsi_venda": 72, "take": 0.8, "stop": -0.4},
    {"nome": "RSI-09 Moderado Seguro", "rsi_compra": 29, "rsi_venda": 71, "take": 0.75, "stop": -0.4},
    {"nome": "RSI-10 Clássico", "rsi_compra": 30, "rsi_venda": 70, "take": 0.7, "stop": -0.35},

    {"nome": "RSI-11 Moderado A", "rsi_compra": 31, "rsi_venda": 69, "take": 0.65, "stop": -0.35},
    {"nome": "RSI-12 Moderado B", "rsi_compra": 32, "rsi_venda": 68, "take": 0.6, "stop": -0.35},
    {"nome": "RSI-13 Moderado C", "rsi_compra": 33, "rsi_venda": 67, "take": 0.55, "stop": -0.3},
    {"nome": "RSI-14 Moderado D", "rsi_compra": 34, "rsi_venda": 66, "take": 0.55, "stop": -0.3},
    {"nome": "RSI-15 Moderado E", "rsi_compra": 35, "rsi_venda": 65, "take": 0.5, "stop": -0.3},
    {"nome": "RSI-16 Scalper Leve", "rsi_compra": 36, "rsi_venda": 64, "take": 0.45, "stop": -0.28},
    {"nome": "RSI-17 Scalper Médio", "rsi_compra": 37, "rsi_venda": 63, "take": 0.4, "stop": -0.25},
    {"nome": "RSI-18 Scalper Forte", "rsi_compra": 38, "rsi_venda": 62, "take": 0.35, "stop": -0.25},
    {"nome": "RSI-19 Rápido", "rsi_compra": 39, "rsi_venda": 61, "take": 0.3, "stop": -0.22},
    {"nome": "RSI-20 Agressivo", "rsi_compra": 40, "rsi_venda": 60, "take": 0.25, "stop": -0.2},

    {"nome": "RSI-21 Micro Scalp", "rsi_compra": 41, "rsi_venda": 59, "take": 0.22, "stop": -0.18},
    {"nome": "RSI-22 Muito Rápido", "rsi_compra": 42, "rsi_venda": 58, "take": 0.2, "stop": -0.18},
    {"nome": "RSI-23 Teste Rápido", "rsi_compra": 43, "rsi_venda": 57, "take": 0.18, "stop": -0.15},
    {"nome": "RSI-24 Ultra Rápido", "rsi_compra": 44, "rsi_venda": 56, "take": 0.15, "stop": -0.15},
    {"nome": "RSI-25 Hiper Rápido", "rsi_compra": 45, "rsi_venda": 55, "take": 0.12, "stop": -0.12},

    {"nome": "RSI-26 Queda Forte", "rsi_compra": 19, "rsi_venda": 76, "take": 1.0, "stop": -0.5},
    {"nome": "RSI-27 Queda Moderada", "rsi_compra": 23, "rsi_venda": 72, "take": 0.8, "stop": -0.4},
    {"nome": "RSI-28 Queda Curta", "rsi_compra": 28, "rsi_venda": 68, "take": 0.6, "stop": -0.35},
    {"nome": "RSI-29 Repique", "rsi_compra": 33, "rsi_venda": 63, "take": 0.45, "stop": -0.3},
    {"nome": "RSI-30 Repique Rápido", "rsi_compra": 38, "rsi_venda": 58, "take": 0.25, "stop": -0.2},

    {"nome": "RSI-31 Alta Forte", "rsi_compra": 35, "rsi_venda": 78, "take": 1.0, "stop": -0.5},
    {"nome": "RSI-32 Alta Moderada", "rsi_compra": 38, "rsi_venda": 74, "take": 0.8, "stop": -0.4},
    {"nome": "RSI-33 Alta Curta", "rsi_compra": 40, "rsi_venda": 70, "take": 0.6, "stop": -0.3},
    {"nome": "RSI-34 Pullback Alta", "rsi_compra": 42, "rsi_venda": 68, "take": 0.45, "stop": -0.25},
    {"nome": "RSI-35 Continuação Alta", "rsi_compra": 44, "rsi_venda": 66, "take": 0.35, "stop": -0.22},

    {"nome": "RSI-36 Lateral Seguro", "rsi_compra": 30, "rsi_venda": 70, "take": 0.4, "stop": -0.25},
    {"nome": "RSI-37 Lateral Moderado", "rsi_compra": 34, "rsi_venda": 66, "take": 0.3, "stop": -0.2},
    {"nome": "RSI-38 Lateral Rápido", "rsi_compra": 38, "rsi_venda": 62, "take": 0.22, "stop": -0.18},
    {"nome": "RSI-39 Lateral Micro", "rsi_compra": 42, "rsi_venda": 58, "take": 0.15, "stop": -0.12},
    {"nome": "RSI-40 Lateral Teste", "rsi_compra": 45, "rsi_venda": 55, "take": 0.1, "stop": -0.1},

    {"nome": "RSI-41 Volatilidade Baixa", "rsi_compra": 36, "rsi_venda": 64, "take": 0.2, "stop": -0.15},
    {"nome": "RSI-42 Volatilidade Média", "rsi_compra": 32, "rsi_venda": 68, "take": 0.5, "stop": -0.3},
    {"nome": "RSI-43 Volatilidade Alta", "rsi_compra": 26, "rsi_venda": 74, "take": 0.9, "stop": -0.45},
    {"nome": "RSI-44 Volatilidade Extrema", "rsi_compra": 20, "rsi_venda": 80, "take": 1.4, "stop": -0.7},
    {"nome": "RSI-45 Segurança Máxima", "rsi_compra": 18, "rsi_venda": 82, "take": 1.6, "stop": -0.8},

    {"nome": "RSI-46 Entrada Balanceada", "rsi_compra": 31, "rsi_venda": 69, "take": 0.55, "stop": -0.3},
    {"nome": "RSI-47 Entrada Técnica", "rsi_compra": 29, "rsi_venda": 71, "take": 0.7, "stop": -0.35},
    {"nome": "RSI-48 Saída Rápida", "rsi_compra": 37, "rsi_venda": 60, "take": 0.28, "stop": -0.2},
    {"nome": "RSI-49 Alvo Maior", "rsi_compra": 27, "rsi_venda": 73, "take": 1.1, "stop": -0.55},
    {"nome": "RSI-50 Controle Geral", "rsi_compra": 30, "rsi_venda": 70, "take": 0.8, "stop": -0.4},
]


def calcular_variacao_percentual(qtd=10):
    if len(precos) < qtd + 1 or precos[-qtd] == 0:
        return 0

    return ((precos[-1] - precos[-qtd]) / precos[-qtd]) * 100


def escolher_estrategia_rsi_auto(rsi):
    variacao = calcular_variacao_percentual(10)

    if abs(variacao) >= 0.8:
        if rsi <= 30:
            indice = 43
        elif rsi >= 70:
            indice = 44
        else:
            indice = 42

    elif variacao >= 0.3:
        if rsi < 45:
            indice = 30
        elif rsi > 65:
            indice = 34
        else:
            indice = 32

    elif variacao <= -0.3:
        if rsi < 30:
            indice = 25
        elif rsi > 60:
            indice = 29
        else:
            indice = 27

    elif 45 <= rsi <= 55:
        indice = 39

    elif rsi < 25:
        indice = 1

    elif rsi < 30:
        indice = 6

    elif rsi < 35:
        indice = 11

    elif rsi < 40:
        indice = 16

    elif rsi < 45:
        indice = 20

    elif rsi > 75:
        indice = 4

    elif rsi > 70:
        indice = 8

    elif rsi > 65:
        indice = 13

    elif rsi > 60:
        indice = 18

    else:
        indice = 49

    estrategia = ESTRATEGIAS_RSI_AUTO[indice]
    estrategia["variacao"] = variacao
    return estrategia


# =========================================================
# BINANCE REAL - ORDENS SPOT BTCUSDT
# =========================================================

SYMBOL = "BTCUSDT"


def api_real_pronta():
    return binance_client is not None and pegar_saldo_real is not None


def atualizar_saldo_real_agora():
    global saldo, btc

    if not api_real_pronta():
        return False

    try:
        saldo_real, btc_real = pegar_saldo_real()
        saldo = float(saldo_real)
        btc = float(btc_real)
        return True
    except Exception as e:
        print("Erro ao atualizar saldo real:", e)
        return False


def pegar_regras_symbol():
    if not api_real_pronta():
        return None

    info = binance_client.get_symbol_info(SYMBOL)

    regras = {
        "step_size": 0.000001,
        "min_qty": 0.0,
        "min_notional": 5.0
    }

    for f in info.get("filters", []):
        if f.get("filterType") == "LOT_SIZE":
            regras["step_size"] = float(f.get("stepSize", 0.000001))
            regras["min_qty"] = float(f.get("minQty", 0.0))

        if f.get("filterType") in ("MIN_NOTIONAL", "NOTIONAL"):
            regras["min_notional"] = float(
                f.get("minNotional", f.get("notional", 5.0))
            )

    return regras


def arredondar_qtd(qtd, step_size):
    step = Decimal(str(step_size))
    quantidade = Decimal(str(qtd))
    return float((quantidade // step) * step)


def valor_minimo_ordem():
    try:
        regras = pegar_regras_symbol()
        return float(regras["min_notional"])
    except Exception:
        return 5.0


def ordem_compra_real(valor_usdt):
    if not api_real_pronta():
        raise Exception("API real não conectada. Verifique binance_real.py e .env")

    minimo = valor_minimo_ordem()

    if valor_usdt < minimo:
        raise Exception(f"Valor da compra ${valor_usdt:.2f} menor que mínimo aproximado ${minimo:.2f}")

    ordem = binance_client.order_market_buy(
        symbol=SYMBOL,
        quoteOrderQty=round(float(valor_usdt), 2)
    )

    qtd_executada = float(ordem.get("executedQty", 0) or 0)
    valor_pago = float(ordem.get("cummulativeQuoteQty", 0) or 0)

    preco_medio = 0
    if qtd_executada > 0:
        preco_medio = valor_pago / qtd_executada

    return ordem, qtd_executada, preco_medio, valor_pago


def ordem_venda_real(qtd_btc):
    if not api_real_pronta():
        raise Exception("API real não conectada. Verifique binance_real.py e .env")

    regras = pegar_regras_symbol()
    qtd_ajustada = arredondar_qtd(qtd_btc, regras["step_size"])

    if qtd_ajustada <= 0 or qtd_ajustada < regras["min_qty"]:
        raise Exception("Quantidade de BTC menor que o mínimo permitido pela Binance")

    valor_estimado = qtd_ajustada * preco_atual
    if valor_estimado < regras["min_notional"]:
        raise Exception(
            f"Valor da venda ${valor_estimado:.2f} menor que mínimo aproximado ${regras['min_notional']:.2f}"
        )

    ordem = binance_client.order_market_sell(
        symbol=SYMBOL,
        quantity=f"{qtd_ajustada:.8f}"
    )

    qtd_executada = float(ordem.get("executedQty", 0) or 0)
    valor_recebido = float(ordem.get("cummulativeQuoteQty", 0) or 0)

    preco_medio = 0
    if qtd_executada > 0:
        preco_medio = valor_recebido / qtd_executada

    return ordem, qtd_executada, preco_medio, valor_recebido



def pegar_preco_ativo_usdt(asset):
    """
    Converte a comissão para USDT quando a Binance cobra em BTC, BNB ou outro ativo.
    Se não conseguir converter, retorna 0 para não travar o robô.
    """
    try:
        asset = str(asset).upper()

        if asset == "USDT":
            return 1.0

        if asset == "BTC":
            return preco_atual if preco_atual > 0 else pegar_preco()

        par = f"{asset}USDT"
        ticker = binance_client.get_symbol_ticker(symbol=par)
        return float(ticker["price"])

    except Exception:
        return 0.0


def calcular_taxa_ordem_usdt(ordem):
    """
    Soma as taxas reais que vieram nos fills da ordem da Binance e converte para USDT.
    Exemplo:
    - comissão em USDT: soma direto
    - comissão em BTC: comissão * preço BTC
    - comissão em BNB: comissão * preço BNBUSDT
    """
    total_taxa_usdt = 0.0

    try:
        fills = ordem.get("fills", [])

        for fill in fills:
            comissao = float(fill.get("commission", 0) or 0)
            ativo = fill.get("commissionAsset", "USDT")

            preco_ativo = pegar_preco_ativo_usdt(ativo)

            if preco_ativo > 0:
                total_taxa_usdt += comissao * preco_ativo

    except Exception:
        pass

    return total_taxa_usdt

def salvar_trade(tipo, preco, lucro=0):
    trades = ler_json(TRADES, [])

    trades.append({
        "hora": datetime.now().strftime("%H:%M:%S"),
        "tipo": tipo,
        "preco": float(preco),
        "btc": float(btc),
        "saldo": float(saldo),
        "lucro": float(lucro)
    })

    salvar_json(TRADES, trades)


def adicionar_operacao(tipo, preco, qtd, lucro, status):
    hora = datetime.now().strftime("%H:%M:%S")

    operacoes_tabela.insert(
        "",
        0,
        values=(
            hora,
            tipo,
            f"${preco:.2f}",
            f"{qtd:.6f}",
            f"${saldo:.2f}",
            f"${lucro:.4f}",
            status
        )
    )


def atualizar_operacoes(texto):
    operacoes_box.insert("end", f"[{datetime.now().strftime('%H:%M:%S')}] {texto}\n")
    operacoes_box.see("end")


def comprar():
    global saldo, btc, preco_compra, operacoes_hoje, ordem_em_andamento, btc_posicao_robo, taxa_compra_usdt

    if ordem_em_andamento:
        atualizar_operacoes("⏳ Ordem em andamento. Aguarde...")
        return

    config = ler_json(ESTRATEGIA, padrao_estrategia())

    if not atualizar_saldo_real_agora():
        atualizar_operacoes("❌ API real não conectada. Compra cancelada.")
        return

    if saldo <= 0:
        atualizar_operacoes("⚠️ Compra bloqueada: saldo USDT insuficiente")
        return

    if preco_atual <= 0:
        atualizar_operacoes("⚠️ Compra bloqueada: preço BTC ainda não carregou")
        return

    valor_entrada = saldo * (float(config["entrada"]) / 100)

    minimo = valor_minimo_ordem()
    if valor_entrada < minimo:
        atualizar_operacoes(
            f"⚠️ Compra bloqueada: entrada ${valor_entrada:.2f} menor que mínimo aproximado ${minimo:.2f}"
        )
        return

    ordem_em_andamento = True

    try:
        ordem, qtd_btc, preco_medio, valor_pago = ordem_compra_real(valor_entrada)

        if qtd_btc <= 0:
            atualizar_operacoes("⚠️ Compra enviada, mas sem quantidade executada")
            return

        preco_compra = preco_medio if preco_medio > 0 else preco_atual
        btc_posicao_robo = qtd_btc
        taxa_compra_usdt = calcular_taxa_ordem_usdt(ordem)
        salvar_state(True)
        operacoes_hoje += 1

        atualizar_saldo_real_agora()

        salvar_trade("COMPRA_REAL", preco_compra, 0)
        adicionar_operacao("COMPRA REAL", preco_compra, qtd_btc, 0, "ABERTA")
        atualizar_operacoes(
            f"🟢 COMPRA REAL BTC @ ${preco_compra:.2f} | Valor: ${valor_pago:.2f} | Qtd: {qtd_btc:.8f} | Taxa: ${taxa_compra_usdt:.4f}"
        )

    except Exception as e:
        atualizar_operacoes(f"❌ ERRO COMPRA REAL: {e}")

    finally:
        ordem_em_andamento = False


def vender():
    global saldo, btc, preco_compra, lucro_total, ordem_em_andamento, btc_posicao_robo, taxa_compra_usdt

    if ordem_em_andamento:
        atualizar_operacoes("⏳ Ordem em andamento. Aguarde...")
        return

    if not atualizar_saldo_real_agora():
        atualizar_operacoes("❌ API real não conectada. Venda cancelada.")
        return

    if btc_posicao_robo <= 0:
        atualizar_operacoes("⚠️ Venda bloqueada: não existe posição aberta pelo robô")
        return

    if preco_atual <= 0:
        atualizar_operacoes("⚠️ Venda bloqueada: preço BTC ainda não carregou")
        return

    ordem_em_andamento = True

    try:
        qtd_vendida_antes = btc_posicao_robo
        ordem, qtd_vendida, preco_medio, valor_recebido = ordem_venda_real(qtd_vendida_antes)

        preco_saida = preco_medio if preco_medio > 0 else preco_atual
        taxa_venda_usdt = calcular_taxa_ordem_usdt(ordem)

        valor_compra = qtd_vendida * preco_compra if preco_compra > 0 else 0
        taxas_total = taxa_compra_usdt + taxa_venda_usdt

        if valor_compra > 0:
            lucro = valor_recebido - valor_compra - taxas_total
        else:
            lucro = 0

        lucro_total += lucro

        btc_posicao_robo = 0.0
        taxa_compra_usdt = 0.0
        salvar_state(False)
        atualizar_saldo_real_agora()

        salvar_trade("VENDA_REAL", preco_saida, lucro)

        status = "LUCRO" if lucro >= 0 else "PREJUÍZO"
        adicionar_operacao("VENDA REAL", preco_saida, qtd_vendida, lucro, status)
        atualizar_operacoes(
            f"🔴 VENDA REAL BTC @ ${preco_saida:.2f} | Valor: ${valor_recebido:.2f} | Taxas: ${taxas_total:.4f} | Lucro Líquido: ${lucro:.4f}"
        )

    except Exception as e:
        atualizar_operacoes(f"❌ ERRO VENDA REAL: {e}")

    finally:
        ordem_em_andamento = False


def toggle_auto():
    config = ler_json(ESTRATEGIA, padrao_estrategia())
    config["auto"] = not config["auto"]
    salvar_json(ESTRATEGIA, config)

    if config["auto"]:
        auto_btn.config(text="✅ AUTO ON", bg=GREEN)
        atualizar_operacoes("✅ AUTO ON - Robô ligado")
        atualizar_operacoes("🤖 Robô começou a analisar o mercado em tempo real")
        atualizar_operacoes("⏳ Aguardando sinal de compra ou venda...")
    else:
        auto_btn.config(text="☷ AUTO OFF", bg=BLUE)
        atualizar_operacoes("⛔ AUTO OFF - Robô desligado")


def set_estrategia(nome):
    config = ler_json(ESTRATEGIA, padrao_estrategia())
    config["estrategia"] = nome
    salvar_json(ESTRATEGIA, config)
    atualizar_operacoes(f"📌 Estratégia alterada para {nome}")


def set_perfil(nome):
    config = ler_json(ESTRATEGIA, padrao_estrategia())
    config["perfil"] = nome

    if nome == "CONSERVADOR":
        config["rsi_compra"] = 25
        config["rsi_venda"] = 75
        config["take_profit"] = 0.5
        config["stop_loss"] = -0.3
        config["entrada"] = 5
        config["cooldown"] = 10
        config["max_operacoes"] = 3
        config["trailing_stop"] = 0.2
        config["meta_diaria"] = 3

    elif nome == "MODERADO":
        config["rsi_compra"] = 30
        config["rsi_venda"] = 70
        config["take_profit"] = 0.8
        config["stop_loss"] = -0.5
        config["entrada"] = 10
        config["cooldown"] = 5
        config["max_operacoes"] = 5
        config["trailing_stop"] = 0.3
        config["meta_diaria"] = 5

    elif nome == "AGRESSIVO":
        config["rsi_compra"] = 40
        config["rsi_venda"] = 60
        config["take_profit"] = 0.3
        config["stop_loss"] = -0.7
        config["entrada"] = 20
        config["cooldown"] = 2
        config["max_operacoes"] = 10
        config["trailing_stop"] = 0.2
        config["meta_diaria"] = 10

    salvar_json(ESTRATEGIA, config)

    for chave, entrada in campos.items():
        if chave in config:
            entrada.delete(0, "end")
            entrada.insert(0, str(config[chave]))

    atualizar_operacoes(f"📌 Perfil alterado para {nome}")
    atualizar_operacoes("⚙ Configurações atualizadas automaticamente")


def obter_float_config(config, chave, padrao):
    try:
        return float(config.get(chave, padrao))
    except:
        return float(padrao)


def obter_int_config(config, chave, padrao):
    try:
        return int(config.get(chave, padrao))
    except:
        return int(padrao)


def definir_regras_estrategia(config, rsi):
    """
    Agora os botões TREND / SCALP / REVERSAL realmente mudam a lógica.
    Também respeita os campos do painel: RSI, Take Profit e Stop Loss.
    """
    modo = str(config.get("estrategia", "SCALP")).upper()

    regras = {
        "modo": modo,
        "rsi_compra": obter_float_config(config, "rsi_compra", 30),
        "rsi_venda": obter_float_config(config, "rsi_venda", 70),
        "take": obter_float_config(config, "take_profit", 1.0),
        "stop": obter_float_config(config, "stop_loss", -1.0),
        "nome": f"{modo} MANUAL",
    }

    # SCALP usa o painel, mas ajusta para operar mais rápido se o usuário escolher SCALP.
    if modo == "SCALP":
        regras["nome"] = "SCALP | RSI + EMA curta"
        regras["take"] = max(0.2, regras["take"])
        regras["stop"] = min(-0.2, regras["stop"])

    # TREND exige confirmação da tendência EMA.
    elif modo == "TREND":
        regras["nome"] = "TREND | RSI + EMA tendência"
        regras["take"] = max(0.8, regras["take"])
        regras["stop"] = min(-0.4, regras["stop"])

    # REVERSAL busca reversão, mas ainda respeita RSI do painel.
    elif modo == "REVERSAL":
        regras["nome"] = "REVERSAL | RSI extremo"
        regras["rsi_compra"] = min(regras["rsi_compra"], 28)
        regras["rsi_venda"] = max(regras["rsi_venda"], 72)
        regras["take"] = max(0.6, regras["take"])
        regras["stop"] = min(-0.5, regras["stop"])

    return regras


def permitir_compra_por_estrategia(modo, rsi, rsi_compra, tendencia_alta, tendencia_fraca, ema9, ema21, ema200):
    """
    Decide se pode comprar sem mudar o painel:
    - TREND: compra só a favor da tendência.
    - SCALP: compra se RSI der entrada e EMA curta não estiver claramente fraca.
    - REVERSAL: compra em sobrevenda forte; se EMA estiver fraca, exige RSI ainda mais baixo.
    """
    modo = str(modo).upper()

    if modo == "TREND":
        return rsi <= rsi_compra and tendencia_alta

    if modo == "SCALP":
        return rsi <= rsi_compra and not tendencia_fraca

    if modo == "REVERSAL":
        if tendencia_fraca:
            return rsi <= min(rsi_compra, 22)
        return rsi <= rsi_compra

    return rsi <= rsi_compra and not tendencia_fraca


def robo_auto():
    ultimo_log = 0
    ultimo_log_bloqueio = 0
    ultima_estrategia_logada = ""

    while True:
        try:
            config = ler_json(ESTRATEGIA, padrao_estrategia())

            if config["auto"]:
                if len(precos) < 21:
                    if time.time() - ultimo_log > 10:
                        root.after(0, lambda: atualizar_operacoes("📊 Coletando preços para iniciar análise..."))
                        ultimo_log = time.time()

                    time.sleep(1)
                    continue

                rsi = calcular_rsi(precos)
                ema9, ema21, ema200, tendencia_alta, tendencia_fraca = filtro_tendencia_ema(precos)

                regras = definir_regras_estrategia(config, rsi)

                modo_estrategia = regras["modo"]
                nome_estrategia = regras["nome"]
                rsi_compra_auto = float(regras["rsi_compra"])
                rsi_venda_auto = float(regras["rsi_venda"])
                take = float(regras["take"])
                stop = float(regras["stop"])

                max_ops = obter_int_config(config, "max_operacoes", 5)
                meta = obter_float_config(config, "meta_diaria", 5)

                if nome_estrategia != ultima_estrategia_logada:
                    root.after(
                        0,
                        lambda nome=nome_estrategia, rc=rsi_compra_auto, rv=rsi_venda_auto, tkp=take, stp=stop:
                        atualizar_operacoes(
                            f"🧠 Estratégia ativa: {nome} | Compra {rc:.0f} / Venda {rv:.0f} | TP {tkp:.2f}% | SL {stp:.2f}%"
                        )
                    )
                    ultima_estrategia_logada = nome_estrategia

                if time.time() - ultimo_log > 10:
                    root.after(
                        0,
                        lambda rsi=rsi, e9=ema9, e21=ema21, e200=ema200, modo=modo_estrategia: atualizar_operacoes(
                            f"🔎 Analisando {modo} | RSI: {rsi:.2f} | EMA9 {e9:.2f} / EMA21 {e21:.2f} / EMA200 {e200:.2f}"
                        )
                    )
                    ultimo_log = time.time()

                # IMPORTANTE:
                # Max Operações bloqueia apenas NOVAS COMPRAS.
                # Ele nunca bloqueia venda de posição aberta.
                if btc_posicao_robo <= 0:
                    if operacoes_hoje >= max_ops:
                        if time.time() - ultimo_log_bloqueio > 10:
                            root.after(0, lambda: atualizar_operacoes("⛔ Limite de operações atingido. Não fará nova compra."))
                            ultimo_log_bloqueio = time.time()
                        time.sleep(1)
                        continue

                    if lucro_total >= meta:
                        if time.time() - ultimo_log_bloqueio > 10:
                            root.after(0, lambda: atualizar_operacoes("🎯 Meta diária atingida. Não fará nova compra."))
                            ultimo_log_bloqueio = time.time()
                        time.sleep(1)
                        continue

                    pode_comprar = permitir_compra_por_estrategia(
                        modo_estrategia,
                        rsi,
                        rsi_compra_auto,
                        tendencia_alta,
                        tendencia_fraca,
                        ema9,
                        ema21,
                        ema200
                    )

                    if pode_comprar:
                        root.after(
                            0,
                            lambda rsi=rsi, rc=rsi_compra_auto, modo=modo_estrategia, e9=ema9, e21=ema21, e200=ema200:
                            atualizar_operacoes(
                                f"🟢 SINAL COMPRA {modo} | RSI {rsi:.2f} <= {rc:.0f} | EMA9 {e9:.2f} / EMA21 {e21:.2f} / EMA200 {e200:.2f}"
                            )
                        )
                        root.after(0, comprar)

                    else:
                        if time.time() - ultimo_log_bloqueio > 10:
                            if rsi <= rsi_compra_auto:
                                root.after(
                                    0,
                                    lambda modo=modo_estrategia, e9=ema9, e21=ema21, e200=ema200:
                                    atualizar_operacoes(
                                        f"⏳ RSI deu compra, mas {modo} bloqueou pela tendência | EMA9 {e9:.2f} / EMA21 {e21:.2f} / EMA200 {e200:.2f}"
                                    )
                                )
                            elif tendencia_fraca:
                                root.after(
                                    0,
                                    lambda e9=ema9, e21=ema21:
                                    atualizar_operacoes(
                                        f"📉 Compra bloqueada por tendência fraca | EMA9 {e9:.2f} < EMA21 {e21:.2f}"
                                    )
                                )
                            ultimo_log_bloqueio = time.time()

                else:
                    if preco_compra <= 0:
                        time.sleep(1)
                        continue

                    resultado = ((preco_atual - preco_compra) / preco_compra) * 100

                    if time.time() - ultimo_log > 10:
                        root.after(
                            0,
                            lambda res=resultado, tkp=take, stp=stop, rsi=rsi, rv=rsi_venda_auto, modo=modo_estrategia:
                            atualizar_operacoes(
                                f"📌 Posição aberta {modo} | Resultado {res:.3f}% | TP {tkp:.2f}% | SL {stp:.2f}% | RSI {rsi:.2f}/{rv:.0f}"
                            )
                        )
                        ultimo_log = time.time()

                    if resultado >= take:
                        root.after(
                            0,
                            lambda res=resultado, tkp=take:
                            atualizar_operacoes(f"🔴 SINAL VENDA TAKE | Resultado {res:.3f}% >= {tkp:.2f}%")
                        )
                        root.after(0, vender)

                    elif resultado <= stop:
                        root.after(
                            0,
                            lambda res=resultado, stp=stop:
                            atualizar_operacoes(f"🔴 SINAL VENDA STOP | Resultado {res:.3f}% <= {stp:.2f}%")
                        )
                        root.after(0, vender)

                    elif rsi >= rsi_venda_auto:
                        root.after(
                            0,
                            lambda rsi=rsi, rv=rsi_venda_auto:
                            atualizar_operacoes(f"🔴 SINAL VENDA RSI | RSI {rsi:.2f} >= Venda {rv:.0f}")
                        )
                        root.after(0, vender)

            time.sleep(1)

        except Exception as e:
            print("ERRO AUTO:", e)
            time.sleep(1)


carregar_state()

root = tk.Tk()
root.title("🤖 Robo Trading Simulator")
root.geometry("820x980")
root.resizable(True, True)
root.configure(bg=BG)

# =========================
# ROLAGEM DO PAINEL
# =========================
container_scroll = tk.Frame(root, bg=BG)
container_scroll.pack(fill="both", expand=True)

canvas_scroll = tk.Canvas(container_scroll, bg=BG, highlightthickness=0)
scrollbar_scroll = ttk.Scrollbar(container_scroll, orient="vertical", command=canvas_scroll.yview)

painel_scroll = tk.Frame(canvas_scroll, bg=BG)

janela_canvas = canvas_scroll.create_window((0, 0), window=painel_scroll, anchor="nw")

def atualizar_area_scroll(event=None):
    canvas_scroll.configure(scrollregion=canvas_scroll.bbox("all"))

def ajustar_largura_scroll(event):
    canvas_scroll.itemconfig(janela_canvas, width=event.width)

def rolar_mouse(event):
    canvas_scroll.yview_scroll(int(-1 * (event.delta / 120)), "units")

painel_scroll.bind("<Configure>", atualizar_area_scroll)
canvas_scroll.bind("<Configure>", ajustar_largura_scroll)
canvas_scroll.configure(yscrollcommand=scrollbar_scroll.set)

canvas_scroll.pack(side="left", fill="both", expand=True)
scrollbar_scroll.pack(side="right", fill="y")
root.bind_all("<MouseWheel>", rolar_mouse)

titulo = tk.Label(painel_scroll, text="🤖 Robo Trading Simulator", font=("Arial", 20, "bold"), bg=BG, fg=BLACK)
titulo.pack(pady=(12, 4))

btc_label = tk.Label(painel_scroll, text="BTC: $0.00", font=("Arial", 14, "bold"), bg=BG, fg=BLACK)
btc_label.pack()

saldo_label = tk.Label(painel_scroll, text="Saldo: carregando...", font=("Arial", 9), bg=BG, fg=BLACK)
saldo_label.pack()

carteira_label = tk.Label(painel_scroll, text="BTC: 0.000000", font=("Arial", 9), bg=BG, fg=BLACK)
carteira_label.pack()

total_label = tk.Label(painel_scroll, text="Total: carregando...", font=("Arial", 9), bg=BG, fg=BLACK)
total_label.pack()

lucro_label = tk.Label(painel_scroll, text="Lucro Total: $0.00 | 0.00%", font=("Arial", 9), bg=BG, fg=BLACK)
lucro_label.pack(pady=(3, 8))

acao_label = tk.Label(
    painel_scroll,
    text="Var: 0.000% | Ação: NEUTRO | Estratégia: SCALP | Perfil: MODERADO",
    font=("Arial", 9),
    bg=BG,
    fg=BLACK
)
acao_label.pack()

rsi_label = tk.Label(
    painel_scroll,
    text="RSI Atual: --",
    font=("Arial", 10, "bold"),
    bg=BG,
    fg=BLACK
)
rsi_label.pack(pady=(0, 6))

frame_status = tk.Frame(painel_scroll, bg=BG, bd=1, relief="solid")
frame_status.pack(fill="x", padx=15, pady=(10, 8))

status_label = tk.Label(
    frame_status,
    text="▣ TREND: ESPERA ◯\n⚡ SCALP: ATIVA ◎\n▣ REVERSAL: ESPERA ◯",
    font=("Arial", 8, "bold"),
    bg=BG,
    fg=BLACK,
    justify="left"
)
status_label.pack(pady=9)

frame_botoes = tk.Frame(painel_scroll, bg=BG)
frame_botoes.pack(pady=2)


def botao(parent, texto, cor, fg, row, col, cmd=None, width=13):
    tk.Button(
        parent,
        text=texto,
        bg=cor,
        fg=fg,
        width=width,
        height=1,
        font=("Arial", 8),
        command=cmd,
        relief="raised",
        bd=2
    ).grid(row=row, column=col, padx=5, pady=3)


botao(frame_botoes, "◉ COMPRAR", GREEN, WHITE, 0, 0, comprar)
botao(frame_botoes, "◉ VENDER", RED, WHITE, 0, 1, vender)

auto_btn = tk.Button(
    frame_botoes,
    text="☷ AUTO OFF",
    bg=BLUE,
    fg=WHITE,
    width=13,
    height=1,
    font=("Arial", 8),
    command=toggle_auto,
    relief="raised",
    bd=2
)
auto_btn.grid(row=0, column=2, padx=5, pady=3)

botao(frame_botoes, "▣ MODO", PURPLE, WHITE, 0, 3)

botao(frame_botoes, "▣ TREND", GRAY, WHITE, 1, 0, lambda: set_estrategia("TREND"))
botao(frame_botoes, "⚡ SCALP", GRAY, WHITE, 1, 1, lambda: set_estrategia("SCALP"))
botao(frame_botoes, "▣ REVERSAL", GRAY, WHITE, 1, 2, lambda: set_estrategia("REVERSAL"))

botao(frame_botoes, "◉ CONSERVADOR", GRAY, WHITE, 2, 0, lambda: set_perfil("CONSERVADOR"), 16)
botao(frame_botoes, "○ MODERADO", YELLOW, BLACK, 2, 1, lambda: set_perfil("MODERADO"), 16)
botao(frame_botoes, "◉ AGRESSIVO", GRAY, WHITE, 2, 2, lambda: set_perfil("AGRESSIVO"), 16)

frame_config = tk.Frame(painel_scroll, bg=BG, bd=1, relief="solid", width=800, height=85)
frame_config.pack(padx=15, pady=(6, 10), fill="x")
frame_config.pack_propagate(False)

tk.Label(
    frame_config,
    text="⚙ CONFIGURAÇÕES",
    font=("Arial", 11, "bold"),
    bg=BG,
    fg=BLACK
).place(x=95, y=8)

campos = {}
config = ler_json(ESTRATEGIA, padrao_estrategia())


def criar_campo(nome, chave, valor, x, y):
    tk.Label(frame_config, text=nome, bg=BG, fg=BLACK, font=("Arial", 8)).place(x=x, y=y)
    entrada = tk.Entry(frame_config, width=10, font=("Arial", 8), bd=0)
    entrada.insert(0, str(valor))
    entrada.place(x=x, y=y + 23, height=19)
    campos[chave] = entrada


criar_campo("RSI Compra", "rsi_compra", config["rsi_compra"], 5, 38)
criar_campo("RSI Venda", "rsi_venda", config["rsi_venda"], 80, 38)
criar_campo("Take %", "take_profit", config["take_profit"], 155, 38)
criar_campo("Stop %", "stop_loss", config["stop_loss"], 230, 38)

criar_campo("% Entrada", "entrada", config["entrada"], 305, 38)
criar_campo("Cooldown", "cooldown", config["cooldown"], 380, 38)
criar_campo("Max Ops", "max_operacoes", config["max_operacoes"], 455, 38)
criar_campo("Trail", "trailing_stop", config["trailing_stop"], 530, 38)

criar_campo("Meta", "meta_diaria", config["meta_diaria"], 605, 38)


def salvar_config_auto():
    config = ler_json(ESTRATEGIA, padrao_estrategia())

    for chave, entrada in campos.items():
        try:
            if chave == "max_operacoes":
                config[chave] = int(entrada.get())
            else:
                config[chave] = float(entrada.get())
        except:
            pass

    salvar_json(ESTRATEGIA, config)
    root.after(1000, salvar_config_auto)


salvar_config_auto()

tk.Label(painel_scroll, text="📋 OPERAÇÕES EM TEMPO REAL", font=("Arial", 12, "bold"), bg=BG, fg=BLACK).pack(pady=(5, 4))

frame_tabela = tk.Frame(painel_scroll, bg=BG)
frame_tabela.pack(padx=15, fill="x")

colunas = ("hora", "tipo", "preco", "btc", "saldo", "lucro", "status")

operacoes_tabela = ttk.Treeview(
    frame_tabela,
    columns=colunas,
    show="headings",
    height=5
)

operacoes_tabela.heading("hora", text="Hora")
operacoes_tabela.heading("tipo", text="Tipo")
operacoes_tabela.heading("preco", text="Preço")
operacoes_tabela.heading("btc", text="Qtd BTC")
operacoes_tabela.heading("saldo", text="Saldo")
operacoes_tabela.heading("lucro", text="Lucro")
operacoes_tabela.heading("status", text="Status")

operacoes_tabela.column("hora", width=75, anchor="center")
operacoes_tabela.column("tipo", width=90, anchor="center")
operacoes_tabela.column("preco", width=110, anchor="center")
operacoes_tabela.column("btc", width=120, anchor="center")
operacoes_tabela.column("saldo", width=100, anchor="center")
operacoes_tabela.column("lucro", width=90, anchor="center")
operacoes_tabela.column("status", width=100, anchor="center")

scroll_tabela = ttk.Scrollbar(frame_tabela, orient="vertical", command=operacoes_tabela.yview)
operacoes_tabela.configure(yscrollcommand=scroll_tabela.set)

operacoes_tabela.pack(side="left", fill="x", expand=True)
scroll_tabela.pack(side="right", fill="y")

tk.Label(painel_scroll, text="▣ Histórico de Preços", bg=BG, fg=BLACK, font=("Arial", 8)).pack(pady=(8, 0))

historico_box = tk.Text(painel_scroll, height=4, width=100, font=("Consolas", 9), bd=1)
historico_box.pack(padx=15)

tk.Label(painel_scroll, text="💰 LOG DO ROBÔ", font=("Arial", 12, "bold"), bg=BG, fg=BLACK).pack(pady=(10, 5))

operacoes_box = tk.Text(painel_scroll, height=7, width=100, font=("Consolas", 9), bd=1)
operacoes_box.pack(padx=15)


def atualizar_tela():
    global preco_atual
    global saldo
    global btc
    global saldo_inicial_real

    if pegar_saldo_real is not None:
        try:
            saldo_real, btc_real = pegar_saldo_real()
            saldo = float(saldo_real)
            btc = float(btc_real)
        except Exception as e:
            print("Erro ao buscar saldo real:", e)

    novo_preco = pegar_preco()

    if novo_preco > 0:
        preco_atual = novo_preco
        precos.append(preco_atual)
        historico_precos.append(preco_atual)

        if len(precos) > 250:
            precos.pop(0)

        if len(historico_precos) > 5:
            historico_precos.pop(0)

    total = saldo + (btc * preco_atual)

    if saldo_inicial_real <= 0 and total > 0:
        saldo_inicial_real = total

    if len(precos) >= 2 and precos[-2] > 0:
        variacao = ((precos[-1] - precos[-2]) / precos[-2]) * 100
    else:
        variacao = 0

    config = ler_json(ESTRATEGIA, padrao_estrategia())

    rsi_atual = calcular_rsi(precos) if len(precos) >= 15 else 50
    rsi_label.config(text=f"RSI Atual: {rsi_atual:.2f}")

    acao = "AUTO" if config["auto"] else "NEUTRO"

    btc_label.config(text=f"BTC: ${preco_atual:.2f}")
    saldo_label.config(text=f"Saldo: ${saldo:.2f}")
    carteira_label.config(text=f"BTC: {btc:.6f}")
    total_label.config(text=f"Total: ${total:.2f}")

    base_lucro = saldo_inicial_real if saldo_inicial_real > 0 else 1
    lucro_percentual = ((total - base_lucro) / base_lucro) * 100
    lucro_label.config(text=f"Lucro Total: ${lucro_total:.2f} | {lucro_percentual:.2f}%")

    acao_label.config(
        text=f"Var: {variacao:.3f}% | Ação: {acao} | Estratégia: {config['estrategia']} | Perfil: {config['perfil']}"
    )

    simbolo_auto = "◎" if config["auto"] else "◯"

    status_label.config(
        text=f"▣ TREND: {'ATIVA' if config['estrategia'] == 'TREND' else 'ESPERA'} {simbolo_auto}\n"
             f"⚡ SCALP: {'ATIVA' if config['estrategia'] == 'SCALP' else 'ESPERA'} {simbolo_auto}\n"
             f"▣ REVERSAL: {'ATIVA' if config['estrategia'] == 'REVERSAL' else 'ESPERA'} {simbolo_auto}"
    )

    historico_box.delete("1.0", "end")
    for p in historico_precos:
        historico_box.insert("end", f"${p:.2f}\n")

    salvar_json(DASHBOARD, {
        "preco": preco_atual,
        "saldo": saldo,
        "btc": btc,
        "total": total,
        "lucro_total": lucro_total,
        "saldo_inicial_real": saldo_inicial_real,
        "taxa_compra_usdt": taxa_compra_usdt,
        "api_real_conectada": pegar_saldo_real is not None,
        "rsi": rsi_atual,
        "ema9": calcular_ema(precos, 9),
        "ema21": calcular_ema(precos, 21),
        "ema200": calcular_ema(precos, 200),
        "auto": config["auto"],
        "estrategia": config["estrategia"],
        "perfil": config["perfil"]
    })

    root.after(1000, atualizar_tela)


threading.Thread(target=robo_auto, daemon=True).start()

atualizar_tela()
root.mainloop()