class Aluno:
    def __init__(self, nome):
        self.nome = nome
        self.__notas = []

    def adicionar_nota(self, nota):
        self.__notas.append(nota)

    def media(self):
        if len(self.__notas) == 0:
            return 0

        return sum(self.__notas) / len(self.__notas)


def main():
    aluno = Aluno("Nicolas")
    aluno.adicionar_nota(8)
    aluno.adicionar_nota(7)
    aluno.adicionar_nota(9)

    print("Aluno:", aluno.nome)
    print("Média:", aluno.media())


if __name__ == "__main__":
    main()

