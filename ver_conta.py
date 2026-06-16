from binance_real import client

conta = client.get_account()

for ativo in conta["balances"]:

    livre = float(ativo["free"])
    travado = float(ativo["locked"])

    if livre > 0 or travado > 0:

        print(
            ativo["asset"],
            "Livre:", livre,
            "Travado:", travado
        )