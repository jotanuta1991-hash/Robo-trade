from flask import Flask, jsonify
import threading

app = Flask(__name__)

data = {
    "preco": 0,
    "rsi": 0,
    "lucro": 0,
    "ia": 0,
    "posicao": 0
}

lock = threading.Lock()


# 📡 atualização do robô
def atualizar(novos):
    global data
    with lock:
        data.update(novos)


# 📱 rota PRINCIPAL (CELULAR)
@app.route("/")
def home():
    with lock:
        return jsonify({
            "status": "online",
            "data": data
        })


# 📊 rota limpa (melhor pra debug)
@app.route("/api")
def api():
    with lock:
        return jsonify(data)


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=5000,
        debug=False,
        threaded=True
    )