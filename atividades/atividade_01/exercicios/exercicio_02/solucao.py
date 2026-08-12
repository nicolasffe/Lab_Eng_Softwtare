class Produto:
    def __init__(self, nome, preco):
        self.nome = nome
        self.__preco = preco

    def get_preco(self):
        return self.__preco

    def set_preco(self, novo_preco):
        if novo_preco >= 0:
            self.__preco = novo_preco


class ItemPedido:
    def __init__(self, produto, quantidade):
        self.produto = produto
        self.quantidade = quantidade

    def subtotal(self):
        return self.produto.get_preco() * self.quantidade


def main():
    produto = Produto("Teclado", 120.00)
    item = ItemPedido(produto, 2)

    print("Produto:", produto.nome)
    print("Preço:", produto.get_preco())
    print("Quantidade:", item.quantidade)
    print("Subtotal:", item.subtotal())


if __name__ == "__main__":
    main()

