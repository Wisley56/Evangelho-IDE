import unittest

from evangelho.lexer import tokenizar
from evangelho.tokens import TokenType as T


def tipos(fonte):
    tokens, erros = tokenizar(fonte)
    return [t.tipo for t in tokens], erros


class TestLexer(unittest.TestCase):
    def test_palavras_reservadas(self):
        ts, erros = tipos("genesis batizar pregar discernir vigiai multiplicai apocalipse")
        self.assertEqual(ts, [T.GENESIS, T.BATIZAR, T.PREGAR, T.DISCERNIR, T.VIGIAI,
                              T.MULTIPLICAI, T.APOCALIPSE, T.FIM])
        self.assertEqual(erros, [])

    def test_grafia_acentuada(self):
        ts, _ = tipos("tentação senão até não")
        self.assertEqual(ts, [T.TENTACAO, T.SENAO, T.ATE, T.NAO, T.FIM])

    def test_identificador_com_acento(self):
        tokens, _ = tokenizar("pão_da_vida")
        self.assertEqual(tokens[0].tipo, T.IDENT)
        self.assertEqual(tokens[0].lexema, "pão_da_vida")

    def test_numeros(self):
        tokens, _ = tokenizar("12 3.14")
        self.assertEqual(tokens[0].valor, 12)
        self.assertEqual(tokens[1].valor, 3.14)

    def test_texto_com_escape(self):
        tokens, _ = tokenizar(r'"Ele disse: \"Vinde\"\n"')
        self.assertEqual(tokens[0].valor, 'Ele disse: "Vinde"\n')

    def test_operadores_maior_casamento(self):
        ts, _ = tipos("<= >= == != < > =")
        self.assertEqual(ts, [T.MENOR_IGUAL, T.MAIOR_IGUAL, T.IGUAL, T.DIFERENTE,
                              T.MENOR, T.MAIOR, T.ATRIBUI, T.FIM])

    def test_comentarios_ignorados(self):
        ts, _ = tipos("pregar // comentário\n /* bloco\n longo */ 1;")
        self.assertEqual(ts, [T.PREGAR, T.NUMERO, T.PONTO_VIRGULA, T.FIM])

    def test_posicao(self):
        tokens, _ = tokenizar("genesis\n  pregar 1;")
        self.assertEqual((tokens[1].linha, tokens[1].coluna), (2, 3))

    def test_erro_caractere_invalido(self):
        _, erros = tipos("batizar x = 3 # 2;")
        self.assertEqual(len(erros), 1)
        self.assertIn("'#'", erros[0].mensagem)
        self.assertEqual((erros[0].linha, erros[0].coluna), (1, 15))

    def test_erro_texto_nao_fechado(self):
        _, erros = tipos('pregar "sem fim;')
        self.assertIn("nunca fechado", erros[0].mensagem)

    def test_erro_comentario_nao_fechado(self):
        _, erros = tipos("/* esqueci")
        self.assertEqual(len(erros), 1)

    def test_erro_identificador_com_digito(self):
        _, erros = tipos("batizar 12apostolos = 12;")
        self.assertIn("12apostolos", erros[0].mensagem)


if __name__ == "__main__":
    unittest.main()
