import unittest

from atividades.atividade_01.exercicios.exercicio_03.solucao import Aluno


class TestAluno(unittest.TestCase):
    def test_media_sem_notas(self):
        aluno = Aluno("Teste")
        self.assertEqual(aluno.media(), 0)

    def test_media_com_notas(self):
        aluno = Aluno("Teste")
        aluno.adicionar_nota(8)
        aluno.adicionar_nota(6)

        self.assertEqual(aluno.media(), 7)


if __name__ == "__main__":
    unittest.main()
