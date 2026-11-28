"""Analisador semântico da linguagem Evangelho.

Percorre a AST antes da execução, mantendo uma tabela de símbolos com
escopos aninhados, e verifica regras que a gramática sozinha não garante:

  * uso de nome não declarado (com sugestão de nome parecido);
  * redeclaração no mesmo escopo;
  * atribuição a 'mandamento' (constante) ou a uma parábola;
  * 'ressuscitar' fora de uma parábola;
  * 'consumado' / 'perdoai' fora de um laço;
  * número de argumentos errado em chamadas a parábolas e nativas;
  * chamada de algo que claramente não é parábola (ex.: 5()).

Parábolas são "elevadas" (hoisting) dentro do seu escopo: podem ser chamadas
antes de aparecerem no texto, o que permite recursão mútua.
"""

from dataclasses import dataclass

from . import ast_nodes as ast
from .builtins import NATIVAS
from .errors import ErroSemantico, sugerir


@dataclass
class Simbolo:
    nome: str
    categoria: str        # variavel | mandamento | parabola | parametro | laco | mal | nativa
    escopo: str
    linha: int
    aridade: tuple = None  # (min, max) para parábolas e nativas


class Escopo:
    def __init__(self, nome, pai=None):
        self.nome = nome
        self.pai = pai
        self.simbolos = {}

    def buscar(self, nome):
        e = self
        while e is not None:
            if nome in e.simbolos:
                return e.simbolos[nome]
            e = e.pai
        return None

    def visiveis(self):
        nomes, e = set(), self
        while e is not None:
            nomes.update(e.simbolos)
            e = e.pai
        return nomes


def escopo_global():
    g = Escopo("global")
    for nome, (_, mn, mx, _) in NATIVAS.items():
        g.simbolos[nome] = Simbolo(nome, "nativa", "global", 0, (mn, mx))
    return g


class AnalisadorSemantico:
    def __init__(self, global_=None, repl=False):
        self.escopo = global_ or escopo_global()
        self.repl = repl          # no REPL, redeclarar no escopo global é permitido
        self.erros = []
        self.tabela = []          # todos os símbolos declarados, para exibição
        self.dentro_funcao = 0
        self.dentro_laco = 0

    # ---------------------------------------------------------------- util
    def _erro(self, msg, no, sugestao=None):
        self.erros.append(ErroSemantico(msg, no.linha, no.coluna, sugestao))

    def _declarar(self, nome, categoria, no, aridade=None):
        if nome in self.escopo.simbolos:
            anterior = self.escopo.simbolos[nome]
            if anterior.categoria != "nativa" and not (self.repl and self.escopo.pai is None):
                self._erro(f"'{nome}' já foi declarado neste escopo (linha {anterior.linha})", no)
                return
        if nome in NATIVAS and self.escopo.pai is None:
            self._erro(f"'{nome}' é uma função nativa e não pode ser redeclarada", no)
            return
        s = Simbolo(nome, categoria, self.escopo.nome, no.linha, aridade)
        self.escopo.simbolos[nome] = s
        self.tabela.append(s)

    def _resolver(self, nome, no):
        s = self.escopo.buscar(nome)
        if s is None:
            sug = sugerir(nome, self.escopo.visiveis())
            self._erro(f"'{nome}' não foi batizado (declarado) antes de ser usado", no, sug)
        return s

    def _abrir(self, nome):
        self.escopo = Escopo(nome, self.escopo)

    def _fechar(self):
        self.escopo = self.escopo.pai

    def _elevar_funcoes(self, declaracoes):
        for d in declaracoes:
            if isinstance(d, ast.DeclFuncao):
                n = len(d.parametros)
                self._declarar(d.nome, "parabola", d, (n, n))

    # ---------------------------------------------------------- visitação
    def analisar(self, programa):
        self._elevar_funcoes(programa.declaracoes)
        for d in programa.declaracoes:
            self.visitar(d)
        return self.erros

    def visitar(self, no):
        metodo = getattr(self, f"_v_{type(no).__name__}", None)
        if metodo:
            metodo(no)

    def _bloco(self, bloco, nome="bloco"):
        self._abrir(nome)
        self._elevar_funcoes(bloco.declaracoes)
        for d in bloco.declaracoes:
            self.visitar(d)
        self._fechar()

    # declarações
    def _v_DeclVar(self, no):
        self.visitar(no.valor)
        self._declarar(no.nome, "variavel", no)

    def _v_DeclConst(self, no):
        self.visitar(no.valor)
        self._declarar(no.nome, "mandamento", no)

    def _v_DeclFuncao(self, no):
        # o nome já foi elevado; aqui analisamos o corpo
        self._abrir(f"parabola {no.nome}")
        vistos = set()
        for p in no.parametros:
            if p in vistos:
                self._erro(f"parâmetro '{p}' repetido na parábola '{no.nome}'", no)
            vistos.add(p)
            self._declarar(p, "parametro", no)
        laco_anterior, self.dentro_laco = self.dentro_laco, 0
        self.dentro_funcao += 1
        self._bloco(no.corpo, f"parabola {no.nome}")
        self.dentro_funcao -= 1
        self.dentro_laco = laco_anterior
        self._fechar()

    # comandos
    def _v_Bloco(self, no):
        self._bloco(no)

    def _v_Pregar(self, no):
        self.visitar(no.valor)

    def _v_Ouvir(self, no):
        s = self._resolver(no.nome, no)
        if s and s.categoria in ("mandamento", "parabola", "nativa"):
            self._erro(f"não é possível 'ouvir' em '{no.nome}', que é {s.categoria}", no)

    def _v_Se(self, no):
        for cond, bloco in no.ramos:
            self.visitar(cond)
            self._bloco(bloco)
        if no.senao is not None:
            self._bloco(no.senao)

    def _v_Enquanto(self, no):
        self.visitar(no.condicao)
        self.dentro_laco += 1
        self._bloco(no.corpo, "vigiai")
        self.dentro_laco -= 1

    def _v_Para(self, no):
        self.visitar(no.inicio)
        self.visitar(no.fim)
        if no.passo is not None:
            self.visitar(no.passo)
            if isinstance(no.passo, ast.Literal) and no.passo.valor == 0:
                self._erro("'passo 0' faria o laço multiplicar para sempre", no.passo)
        self._abrir("multiplicai")
        self._declarar(no.variavel, "laco", no)
        self.dentro_laco += 1
        self._bloco(no.corpo, "multiplicai")
        self.dentro_laco -= 1
        self._fechar()

    def _v_Retorno(self, no):
        if self.dentro_funcao == 0:
            self._erro("'ressuscitar' só pode aparecer dentro de uma parábola", no)
        if no.valor is not None:
            self.visitar(no.valor)

    def _v_Consumado(self, no):
        if self.dentro_laco == 0:
            self._erro("'consumado' só pode aparecer dentro de 'vigiai' ou 'multiplicai'", no)

    def _v_Perdoai(self, no):
        if self.dentro_laco == 0:
            self._erro("'perdoai' só pode aparecer dentro de 'vigiai' ou 'multiplicai'", no)

    def _v_Tentacao(self, no):
        self._bloco(no.corpo, "tentacao")
        self._abrir("livrai_nos")
        self._declarar(no.nome_erro, "mal", no)
        self._bloco(no.tratador, "livrai_nos")
        self._fechar()

    def _v_Atribuicao(self, no):
        self.visitar(no.valor)
        s = self._resolver(no.nome, no)
        if s and s.categoria == "mandamento":
            self._erro(f"'{no.nome}' é um mandamento e não pode ser alterado "
                       "(\"Não penseis que vim revogar a lei\" — Mt 5:17)", no)
        elif s and s.categoria in ("parabola", "nativa"):
            self._erro(f"não é possível atribuir a '{no.nome}', que é uma {s.categoria}", no)

    def _v_AtribuicaoIndice(self, no):
        self.visitar(no.alvo)
        self.visitar(no.indice)
        self.visitar(no.valor)

    def _v_ComandoExpr(self, no):
        self.visitar(no.expr)

    # expressões
    def _v_Literal(self, no):
        pass

    def _v_ListaLiteral(self, no):
        for e in no.elementos:
            self.visitar(e)

    def _v_Variavel(self, no):
        self._resolver(no.nome, no)

    def _v_Binario(self, no):
        self.visitar(no.esquerda)
        self.visitar(no.direita)
        if (no.operador in ("/", "%") and isinstance(no.direita, ast.Literal)
                and no.direita.valor == 0 and not isinstance(no.direita.valor, bool)):
            self._erro("divisão por zero — nem os pães se dividem por ninguém", no.direita)

    _v_Logico = _v_Binario

    def _v_Unario(self, no):
        self.visitar(no.operando)

    def _v_Indice(self, no):
        self.visitar(no.alvo)
        self.visitar(no.indice)

    def _v_Chamada(self, no):
        for a in no.argumentos:
            self.visitar(a)
        if isinstance(no.funcao, ast.Variavel):
            s = self._resolver(no.funcao.nome, no.funcao)
            if s is None:
                return
            if s.aridade is not None:
                mn, mx = s.aridade
                n = len(no.argumentos)
                if not mn <= n <= mx:
                    esperado = str(mn) if mn == mx else f"de {mn} a {mx}"
                    self._erro(f"'{s.nome}' espera {esperado} argumento(s), mas recebeu {n}", no)
            elif s.categoria in ("mandamento",):
                self._erro(f"'{s.nome}' é um mandamento, não uma parábola", no)
        elif isinstance(no.funcao, (ast.Literal, ast.ListaLiteral)):
            self._erro("só parábolas podem ser chamadas", no)
        else:
            self.visitar(no.funcao)


def analisar(programa, global_=None, repl=False):
    a = AnalisadorSemantico(global_, repl)
    erros = a.analisar(programa)
    return erros, a
