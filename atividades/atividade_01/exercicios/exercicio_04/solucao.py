class Pedido:
    def __init__(self, numero):
        self.numero = numero
        self.__status = "Pendente"

    def get_status(self):
        return self.__status

    def atualizar_status(self, novo_status):
        status_permitidos = ["Pendente", "Preparando", "Enviado", "Entregue"]

        if novo_status in status_permitidos:
            self.__status = novo_status
        else:
            print("Status inválido")


def main():
    pedido = Pedido(1)

    print("Pedido:", pedido.numero)
    print("Status inicial:", pedido.get_status())

    pedido.atualizar_status("Enviado")

    print("Status atualizado:", pedido.get_status())


if __name__ == "__main__":
    main()

