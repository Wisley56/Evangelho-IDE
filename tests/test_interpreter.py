import unittest

from evangelho import ErroExecucao, compilar
from evangelho.interpreter import Interpretador


def rodar(corpo, entradas=()):
    c = compilar(f"genesis\n{corpo}\napocalipse")
    assert c.ok, [str(e) for e in c.erros]
    saida, fila = [], list(entradas)
    Interpretador(saida=saida.append, entrada=lambda nome: fila.pop(0)).executar(c.arvore)
    return saida


class TestInterpretador(unittest.TestCase):
    def test_aritmetica(self):
        self.assertEqual(
            rodar("pregar 1 + 2 * 3; pregar (1 + 2) * 3; pregar 10 / 4; pregar 10 / 2; pregar 7 % 3;"),
            ["7", "9", "2.5", "5", "1"])

    def test_textos(self):
        self.assertEqual(rodar('pregar "Pães: " + 5; pregar "amém " * 2;'), ["Pães: 5", "amém amém "])

    def test_booleanos(self):
        self.assertEqual(rodar("pregar 1 < 2 e nao trevas; pregar 1 == luz; pregar nada;"),
                         ["luz", "trevas", "nada"])

    def test_discernir(self):
        codigo = """
        multiplicai n de 1 ate 3 {
            discernir (n == 1) { pregar "um"; }
            ou_entao (n == 2) { pregar "dois"; }
            senao { pregar "muitos"; }
        }"""
        self.assertEqual(rodar(codigo), ["um", "dois", "muitos"])

    def test_vigiai_consumado_perdoai(self):
        codigo = """
        batizar i = 0;
        vigiai (luz) {
            i = i + 1;
            discernir (i % 2 == 0) { perdoai; }
            discernir (i > 7) { consumado; }
            pregar i;
        }"""
        self.assertEqual(rodar(codigo), ["1", "3", "5", "7"])

    def test_multiplicai_regressivo_e_passo(self):
        self.assertEqual(rodar("multiplicai i de 3 ate 1 { pregar i; }"), ["3", "2", "1"])
        self.assertEqual(rodar("multiplicai i de 0 ate 10 passo 5 { pregar i; }"), ["0", "5", "10"])

    def test_recursao(self):
        codigo = ("parabola fib(n) { discernir (n < 2) { ressuscitar n; } "
                  "ressuscitar fib(n-1) + fib(n-2); } pregar fib(15);")
        self.assertEqual(rodar(codigo), ["610"])

    def test_closure(self):
        codigo = """
        parabola contador() {
            batizar total = 0;
            parabola mais() { total = total + 1; ressuscitar total; }
            ressuscitar mais;
        }
        batizar c = contador();
        c(); c();
        pregar c();"""
        self.assertEqual(rodar(codigo), ["3"])

    def test_listas(self):
        codigo = "batizar l = [1, 2]; acrescentar(l, 3); l[0] = 10; pregar l; pregar l[-1]; pregar tamanho(l);"
        self.assertEqual(rodar(codigo), ["[10, 2, 3]", "3", "3"])

    def test_tentacao_captura_erro(self):
        codigo = 'tentacao { pregar [1][5]; } livrai_nos (mal) { pregar "pego: " + mal; }'
        self.assertTrue(rodar(codigo)[0].startswith("pego: índice 5"))

    def test_erro_execucao_com_posicao(self):
        c = compilar("genesis\nbatizar z = 0;\npregar 1 / z;\napocalipse")
        with self.assertRaises(ErroExecucao) as ctx:
            Interpretador(saida=lambda s: None).executar(c.arvore)
        self.assertEqual(ctx.exception.linha, 3)

    def test_tipo_invalido(self):
        c = compilar('genesis pregar "a" - 1; apocalipse')
        with self.assertRaises(ErroExecucao):
            Interpretador(saida=lambda s: None).executar(c.arvore)

    def test_ouvir(self):
        codigo = ('batizar nome = ""; batizar idade = 0; ouvir nome; ouvir idade; '
                  'pregar nome + " " + (idade + 1);')
        self.assertEqual(rodar(codigo, ["Maria", "32"]), ["Maria 33"])

    def test_laco_infinito_e_interrompido(self):
        c = compilar("genesis vigiai (luz) { } apocalipse")
        with self.assertRaises(ErroExecucao) as ctx:
            Interpretador(saida=lambda s: None, limite_passos=1000).executar(c.arvore)
        self.assertIn("laço infinito", ctx.exception.mensagem)

    def test_recursao_infinita(self):
        c = compilar("genesis parabola f() { ressuscitar f(); } f(); apocalipse")
        with self.assertRaises(ErroExecucao):
            Interpretador(saida=lambda s: None).executar(c.arvore)


if __name__ == "__main__":
    unittest.main()
