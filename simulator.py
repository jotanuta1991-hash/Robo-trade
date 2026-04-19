class Simulador:
    def __init__(self, saldo_inicial):
        self.saldo = saldo_inicial
        self.btc = 0.0
        self.preco_compra = 0.0
        self.historico = []

    def comprar(self, preco, valor):
        if self.saldo <= 0:
            print("⚠️ Sem saldo para comprar")
            return

        if valor > self.saldo:
            valor = self.saldo

        quantidade = valor / preco

        self.btc += quantidade
        self.saldo -= valor
        self.preco_compra = preco

        print(f"🟢 Comprou BTC | Preço: {preco:.2f} | Saldo: {self.saldo:.2f}")

    def vender(self, preco):
        if self.btc <= 0:
            print("⚠️ Nenhuma posição para vender")
            return 0

        valor_total = self.btc * preco
        lucro_percentual = ((preco - self.preco_compra) / self.preco_compra) * 100

        self.saldo += valor_total

        print(
            f"🔴 Vendeu BTC | Preço: {preco:.2f} | "
            f"Saldo: {self.saldo:.2f} | Lucro: {lucro_percentual:.2f}%"
        )

        # reset posição
        self.btc = 0.0
        self.preco_compra = 0.0

        return lucro_percentual