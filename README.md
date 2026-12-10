# Laboratório de Engenharia de Software

Repositório destinado às atividades da disciplina de **Laboratório de Engenharia de Software**.

Cada entrega fica em uma pasta própria dentro de `atividades/`, facilitando a inclusão das próximas atividades ao longo da disciplina.

## Estrutura do repositório

A atividade final (Motor de Descontos e Limite de Gastos) está em [`atividade-final/`](atividade-final/), com instruções e respostas no [README da pasta](atividade-final/README.md).

```text
.
├── atividade-final/
├── atividades/
│   └── atividade_01/
│       ├── exercicios/
│       │   ├── exercicio_01/
│       │   │   └── solucao.py
│       │   ├── exercicio_02/
│       │   │   └── solucao.py
│       │   ├── exercicio_03/
│       │   │   └── solucao.py
│       │   └── exercicio_04/
│       │       └── solucao.py
│       └── tests/
│           └── test_exercicio_03.py
├── .editorconfig
├── .gitignore
└── README.md
```

## Atividade 01 — Modelagem de Código

Atividade prática envolvendo modelagem de domínio, encapsulamento, TDD e orientação a objetos.

| Exercício | Tema | Implementação | Testes |
| --- | --- | --- | --- |
| 01 | Design vs. código: `Livro`, `Usuario` e `Emprestimo` | [solucao.py](atividades/atividade_01/exercicios/exercicio_01/solucao.py) | — |
| 02 | Entrega incremental: `Produto` e `ItemPedido` | [solucao.py](atividades/atividade_01/exercicios/exercicio_02/solucao.py) | — |
| 03 | Validação com TDD: `Aluno` e cálculo da média | [solucao.py](atividades/atividade_01/exercicios/exercicio_03/solucao.py) | [test_exercicio_03.py](atividades/atividade_01/tests/test_exercicio_03.py) |
| 04 | Simplicidade e XP: status de um `Pedido` | [solucao.py](atividades/atividade_01/exercicios/exercicio_04/solucao.py) | — |

## Como executar a Atividade 01

### Pré-requisito

- Python 3 instalado.

Não há bibliotecas externas para instalar.

Execute os exercícios a partir da raiz do repositório:

```bash
python -m atividades.atividade_01.exercicios.exercicio_01.solucao
python -m atividades.atividade_01.exercicios.exercicio_02.solucao
python -m atividades.atividade_01.exercicios.exercicio_03.solucao
python -m atividades.atividade_01.exercicios.exercicio_04.solucao
```

Execute todos os testes da atividade:

```bash
python -m unittest discover -s atividades/atividade_01/tests -p "test_*.py" -v
```

## Como adicionar as próximas atividades

1. Crie uma pasta como `atividades/atividade_02/`.
2. Dentro dela, organize as soluções em `exercicios/` e os testes em `tests/`.
3. Adicione arquivos `__init__.py` aos diretórios usados como pacotes Python.
4. Atualize este README com a descrição e os comandos da nova atividade.

Para cada exercício, mantenha os exemplos dentro da função `main()`:

```python
def main():
    # Exemplo de uso da solução
    pass


if __name__ == "__main__":
    main()
```

## Convenções

- Pastas de atividades e exercícios numeradas com dois dígitos.
- Código e nomes de classes em português, seguindo o enunciado.
- Testes com a biblioteca padrão `unittest` e nomes iniciados por `test_`.
- Exemplos executáveis dentro da função `main()`.

