import json

def atualizar(data):
    with open("dashboard.json", "w") as f:
        json.dump(data, f)