def parar_e_fechar(simulador, preco):
    if simulador.btc > 0:
        print("🛑 PARANDO ROBÔ E FECHANDO POSIÇÃO...")
        simulador.vender(preco)
    else:
        print("🛑 PARADO (sem posição aberta)")