import unittest

from evangelho import compilar


def erros(corpo):
    return [e.mensagem for e in compilar(f"genesis\n{corpo}\napocalipse").erros]


class TestSemantico(unittest.TestCase):
    def test_programa_valido(self):
        self.assertEqual(erros("batizar x = 1; parabola f(a) { ressuscitar a; } pregar f(x);"), [])

    def test_nao_declarado_com_sugestao(self):
        c = compilar("genesis batizar discipulos = 12; pregar discipulo; apocalipse")
        self.assertIn("não foi batizado", c.erros[0].mensagem)
        self.assertEqual(c.erros[0].sugestao, "discipulos")

    def test_redeclaracao(self):
        self.assertIn("já foi declarado", erros("batizar x = 1; batizar x = 2;")[0])

    def test_sombra_em_bloco_interno_permitida(self):
        self.assertEqual(erros("batizar x = 1; discernir (luz) { batizar x = 2; }"), [])

    def test_mandamento_imutavel(self):
        self.assertIn("mandamento", erros("mandamento PI = 3; PI = 4;")[0])

    def test_ressuscitar_fora_de_parabola(self):
        self.assertIn("ressuscitar", erros("ressuscitar 1;")[0])

    def test_consumado_fora_de_laco(self):
        self.assertIn("consumado", erros("consumado;")[0])

    def test_consumado_em_parabola_dentro_de_laco(self):
        msgs = erros("vigiai (luz) { parabola f() { consumado; } consumado; }")
        self.assertEqual(len(msgs), 1)

    def test_aridade(self):
        self.assertIn("espera 2", erros("parabola f(a, b) { } f(1);")[0])
        self.assertIn("espera 1", erros("tamanho(1, 2);")[0])

    def test_parabola_elevada(self):
        self.assertEqual(erros("pregar depois(); parabola depois() { ressuscitar 1; }"), [])

    def test_variavel_de_laco_fica_no_laco(self):
        self.assertIn("não foi batizado", erros("multiplicai i de 1 ate 3 { } pregar i;")[0])

    def test_divisao_por_zero_literal(self):
        self.assertIn("divisão por zero", erros("pregar 1 / 0;")[0])

    def test_nativa_nao_pode_ser_redeclarada(self):
        self.assertTrue(erros("batizar tamanho = 1;"))


if __name__ == "__main__":
    unittest.main()
