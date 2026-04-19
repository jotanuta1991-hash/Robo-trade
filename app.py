from flask import Flask, render_template_string
import requests

app = Flask(__name__)

saldo = 100.0
btc = 0.0
preco = 0.0

HTML = """
<h2>Simulador Trading</h2>
<p>Preço BTC: {{preco}}</p>
<p>Saldo: {{saldo}}</p>
<p>BTC: {{btc}}</p>

<a href="/comprar">COMPRAR</a><br><br>
<a href="/vender">VENDER</a>
"""

def get_preco():
    global preco
    data = requests.get("https://api.binance.com/api/v3/ticker/price?symbol=BTCUSDT").json()
    preco = float(data["price"])

@app.route("/")
def home():
    get_preco()
    return render_template_string(HTML, preco=preco, saldo=saldo, btc=btc)

@app.route("/comprar")
def comprar():
    global saldo, btc
    get_preco()

    valor = 10
    if saldo >= valor:
        btc += valor / preco
        saldo -= valor

    return home()

@app.route("/vender")
def vender():
    global saldo, btc
    get_preco()

    if btc > 0:
        saldo += btc * preco
        btc = 0

    return home()

app.run(host="0.0.0.0", port=5000)