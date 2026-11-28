import unittest

from evangelho import ast_nodes as ast
from evangelho.lexer import tokenizar
from evangelho.parser import analisar


def parse(corpo, programa=True):
    fonte = f"genesis\n{corpo}\napocalipse" if programa else corpo
    tokens, erros_lex = tokenizar(fonte)
    assert not erros_lex, erros_lex
    return analisar(tokens)


class TestParser(unittest.TestCase):
    def test_programa_vazio(self):
        arvore, erros = parse("")
        self.assertEqual(erros, [])
        self.assertIsInstance(arvore, ast.Programa)

    def test_precedencia(self):
        arvore, _ = parse("pregar 1 + 2 * 3;")
        expr = arvore.declaracoes[0].valor
        self.assertEqual(expr.operador, "+")
        self.assertEqual(expr.direita.operador, "*")

    def test_precedencia_logica(self):
        arvore, _ = parse("pregar nao luz ou trevas e luz;")
        expr = arvore.declaracoes[0].valor
        self.assertEqual(expr.operador, "ou")
        self.assertIsInstance(expr.esquerda, ast.Unario)
        self.assertEqual(expr.direita.operador, "e")

    def test_discernir_completo(self):
        arvore, erros = parse("discernir (1) { } ou_entao (2) { } ou_entao (3) { } senao { }")
        self.assertEqual(erros, [])
        se = arvore.declaracoes[0]
        self.assertEqual(len(se.ramos), 3)
        self.assertIsNotNone(se.senao)

    def test_multiplicai_com_passo(self):
        arvore, erros = parse("multiplicai i de 10 ate 0 passo -2 { pregar i; }")
        self.assertEqual(erros, [])
        para = arvore.declaracoes[0]
        self.assertEqual(para.variavel, "i")
        self.assertIsInstance(para.passo, ast.Unario)

    def test_parabola_e_chamada(self):
        arvore, erros = parse("parabola soma(a, b) { ressuscitar a + b; } pregar soma(1, 2);")
        self.assertEqual(erros, [])
        self.assertEqual(arvore.declaracoes[0].parametros, ["a", "b"])
        self.assertIsInstance(arvore.declaracoes[1].valor, ast.Chamada)

    def test_tentacao(self):
        arvore, erros = parse("tentacao { pregar 1; } livrai_nos (mal) { pregar mal; }")
        self.assertEqual(erros, [])
        self.assertEqual(arvore.declaracoes[0].nome_erro, "mal")

    def test_atribuicao_indice(self):
        arvore, erros = parse("batizar l = [1, 2]; l[0] = 5;")
        self.assertEqual(erros, [])
        self.assertIsInstance(arvore.declaracoes[1], ast.AtribuicaoIndice)

    def test_falta_genesis(self):
        _, erros = parse("pregar 1; apocalipse", programa=False)
        self.assertIn("genesis", erros[0].mensagem)

    def test_falta_apocalipse(self):
        _, erros = parse("genesis pregar 1;", programa=False)
        self.assertIn("apocalipse", erros[0].mensagem)

    def test_falta_ponto_virgula_aponta_linha_anterior(self):
        _, erros = parse("batizar x = 1\npregar x;")
        self.assertEqual(len(erros), 1)
        self.assertEqual(erros[0].linha, 2)  # linha 2 do fonte (a 1 é 'genesis')

    def test_sugestao_palavra_reservada(self):
        _, erros = parse('pregr "oi";')
        self.assertEqual(erros[0].sugestao, "pregar")

    def test_varios_erros_recuperacao(self):
        _, erros = parse("batizar = 1;\npregar (1 + ;\nbatizar y = 2;\nvigiai luz { }")
        self.assertGreaterEqual(len(erros), 3)

    def test_atribuicao_invalida(self):
        _, erros = parse("1 + 2 = 3;")
        self.assertIn("atribuir", erros[0].mensagem)

    def test_bloco_nao_fechado(self):
        _, erros = parse("vigiai (luz) { pregar 1;")
        self.assertTrue(any("nunca foi fechado" in e.mensagem for e in erros))


if __name__ == "__main__":
    unittest.main()
