class Livro:
    def __init__(self, titulo):
        self.titulo = titulo
        self.disponivel = True


class Usuario:
    def __init__(self, nome):
        self.nome = nome
        self.emprestimos = []


class Emprestimo:
    def __init__(self, usuario, livro):
        self.usuario = usuario
        self.livro = livro


def main():
    livro = Livro("O Pequeno Príncipe")
    usuario = Usuario("Nicolas")
    emprestimo = Emprestimo(usuario, livro)

    usuario.emprestimos.append(emprestimo)
    livro.disponivel = False

    print("Livro:", livro.titulo)
    print("Usuário:", usuario.nome)
    print("Disponível:", livro.disponivel)
    print("Empréstimos ativos:", len(usuario.emprestimos))


if __name__ == "__main__":
    main()

