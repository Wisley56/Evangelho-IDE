"""Interpretador (tree-walking) da linguagem Evangelho.

Avalia a AST diretamente. Variáveis vivem em ambientes encadeados
(cada bloco cria um novo ambiente que aponta para o de fora). O controle de
fluxo (consumado, perdoai, ressuscitar) é feito com exceções internas do
Python, que "sobem" pela pilha de chamadas até o laço ou a parábola.
"""

import sys

from . import ast_nodes as ast
from .builtins import NATIVAS, para_texto, tipo_de
from .errors import ErroExecucao

sys.setrecursionlimit(max(sys.getrecursionlimit(), 6000))


# ------------------------------------------------- sinais de controle de fluxo
class _Consumado(Exception):
    pass


class _Perdoai(Exception):
    pass


class _Ressuscitar(Exception):
    def __init__(self, valor):
        self.valor = valor


# ------------------------------------------------------------------ valores
class Ambiente:
    def __init__(self, pai=None):
        self.pai = pai
        self.valores = {}

    def definir(self, nome, valor):
        self.valores[nome] = valor

    def _achar(self, nome):
        a = self
        while a is not None:
            if nome in a.valores:
                return a
            a = a.pai
        return None

    def obter(self, nome, no):
        a = self._achar(nome)
        if a is None:
            raise ErroExecucao(f"'{nome}' não existe", no.linha, no.coluna)
        return a.valores[nome]

    def atribuir(self, nome, valor, no):
        a = self._achar(nome)
        if a is None:
            raise ErroExecucao(f"'{nome}' não existe", no.linha, no.coluna)
        a.valores[nome] = valor


class Parabola:
    """Função definida pelo usuário (guarda o ambiente onde nasceu: closure)."""

    def __init__(self, decl, ambiente):
        self.decl = decl
        self.ambiente = ambiente
        self.nome = decl.nome

    def chamar(self, interp, args, no):
        if len(args) != len(self.decl.parametros):
            raise ErroExecucao(
                f"'{self.nome}' espera {len(self.decl.parametros)} argumento(s), recebeu {len(args)}",
                no.linha, no.coluna)
        amb = Ambiente(self.ambiente)
        for nome, valor in zip(self.decl.parametros, args):
            amb.definir(nome, valor)
        try:
            interp._executar_bloco(self.decl.corpo.declaracoes, Ambiente(amb))
        except _Ressuscitar as r:
            return r.valor
        return None


class Nativa:
    def __init__(self, nome, func):
        self.nome = nome
        self.func = func

    def chamar(self, interp, args, no):
        _, mn, mx, _ = NATIVAS[self.nome]
        if not mn <= len(args) <= mx:
            raise ErroExecucao(f"'{self.nome}' recebeu {len(args)} argumento(s)", no.linha, no.coluna)
        return self.func(args, no)


def verdadeiro(v):
    """Regra de 'verdade': trevas, nada, 0, "" e [] são falsos; o resto é luz."""
    if v is None or v is False:
        return False
    if isinstance(v, (int, float, str, list)) and not isinstance(v, bool):
        return bool(v)
    return True


def _eh_numero(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _iguais(a, b):
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    return a == b


# ------------------------------------------------------------- interpretador
class Interpretador:
    def __init__(self, saida=None, entrada=None, limite_passos=2_000_000, saida_evangelho=None):
        self.saida = saida or (lambda texto: print(texto))
        # a IDE pode receber o Evangelho estruturado para exibi-lo formatado
        self.saida_evangelho = saida_evangelho
        self.entrada = entrada or (lambda nome: input(f"{nome}? "))
        self.limite_passos = limite_passos
        self.passos = 0
        self.globais = Ambiente()
        for nome, (func, *_resto) in NATIVAS.items():
            self.globais.definir(nome, Nativa(nome, func))

    # ------------------------------------------------------------- entrada
    def executar(self, programa):
        """Executa um Programa no ambiente global. Erros sobem como ErroExecucao."""
        self.passos = 0
        try:
            self._executar_bloco(programa.declaracoes, self.globais, novo=False)
        except RecursionError:
            raise ErroExecucao("recursão profunda demais — a parábola chama a si mesma sem fim", 0, 0)
        except (_Consumado, _Perdoai, _Ressuscitar):
            raise ErroExecucao("controle de fluxo fora de lugar", 0, 0)

    def _passo(self, no):
        self.passos += 1
        if self.passos > self.limite_passos:
            raise ErroExecucao(
                f"mais de {self.limite_passos} passos executados — laço infinito? "
                "(\"Até quando, Senhor?\" — Sl 13:1)", no.linha, no.coluna)

    def _executar_bloco(self, declaracoes, ambiente, novo=True):
        # parábolas são elevadas: existem desde o início do bloco
        for d in declaracoes:
            if isinstance(d, ast.DeclFuncao):
                ambiente.definir(d.nome, Parabola(d, ambiente))
        for d in declaracoes:
            self._exec(d, ambiente)

    def _exec(self, no, amb):
        self._passo(no)
        getattr(self, f"_x_{type(no).__name__}")(no, amb)

    # ---------------------------------------------------------- comandos
    def _x_DeclVar(self, no, amb):
        amb.definir(no.nome, self.avaliar(no.valor, amb))

    _x_DeclConst = _x_DeclVar

    def _x_DeclFuncao(self, no, amb):
        pass  # já definida na elevação

    def _x_Bloco(self, no, amb):
        self._executar_bloco(no.declaracoes, Ambiente(amb))

    def _x_Pregar(self, no, amb):
        valor = self.avaliar(no.valor, amb)
        if self.saida_evangelho and hasattr(valor, "leitura"):
            self.saida_evangelho(valor.leitura)
        else:
            self.saida(para_texto(valor))

    def _x_Ouvir(self, no, amb):
        bruto = self.entrada(no.nome)
        if bruto is None:
            bruto = ""
        texto = str(bruto).strip()
        try:
            valor = float(texto.replace(",", ".")) if "." in texto or "," in texto else int(texto)
        except ValueError:
            valor = str(bruto)
        amb.atribuir(no.nome, valor, no)

    def _x_Se(self, no, amb):
        for cond, bloco in no.ramos:
            if verdadeiro(self.avaliar(cond, amb)):
                self._x_Bloco(bloco, amb)
                return
        if no.senao is not None:
            self._x_Bloco(no.senao, amb)

    def _x_Enquanto(self, no, amb):
        while verdadeiro(self.avaliar(no.condicao, amb)):
            self._passo(no)
            try:
                self._x_Bloco(no.corpo, amb)
            except _Consumado:
                break
            except _Perdoai:
                continue

    def _x_Para(self, no, amb):
        inicio = self.avaliar(no.inicio, amb)
        fim = self.avaliar(no.fim, amb)
        for v, nome in ((inicio, "inicial"), (fim, "final")):
            if not _eh_numero(v):
                raise ErroExecucao(f"o valor {nome} do 'multiplicai' deve ser número, não {tipo_de(v)}",
                                   no.linha, no.coluna)
        if no.passo is not None:
            passo = self.avaliar(no.passo, amb)
        else:
            passo = 1 if fim >= inicio else -1  # conta para trás sozinho: de 10 ate 1
        for v, nome in ((passo, "do passo"),):
            if not _eh_numero(v):
                raise ErroExecucao(f"o valor {nome} do 'multiplicai' deve ser número, não {tipo_de(v)}",
                                   no.linha, no.coluna)
        if passo == 0:
            raise ErroExecucao("'passo' não pode ser 0", no.linha, no.coluna)
        i = inicio
        while (i <= fim) if passo > 0 else (i >= fim):
            self._passo(no)
            escopo = Ambiente(amb)
            escopo.definir(no.variavel, i)
            try:
                self._executar_bloco(no.corpo.declaracoes, escopo)
            except _Consumado:
                break
            except _Perdoai:
                pass
            i += passo

    def _x_Retorno(self, no, amb):
        raise _Ressuscitar(None if no.valor is None else self.avaliar(no.valor, amb))

    def _x_Consumado(self, no, amb):
        raise _Consumado()

    def _x_Perdoai(self, no, amb):
        raise _Perdoai()

    def _x_Tentacao(self, no, amb):
        try:
            self._x_Bloco(no.corpo, amb)
        except ErroExecucao as mal:
            escopo = Ambiente(amb)
            escopo.definir(no.nome_erro, mal.mensagem)
            self._executar_bloco(no.tratador.declaracoes, escopo)

    def _x_Atribuicao(self, no, amb):
        amb.atribuir(no.nome, self.avaliar(no.valor, amb), no)

    def _x_AtribuicaoIndice(self, no, amb):
        alvo = self.avaliar(no.alvo, amb)
        indice = self.avaliar(no.indice, amb)
        valor = self.avaliar(no.valor, amb)
        if not isinstance(alvo, list):
            raise ErroExecucao(f"só posições de lista podem receber valor, não {tipo_de(alvo)}",
                               no.linha, no.coluna)
        alvo[self._indice_valido(alvo, indice, no)] = valor

    def _x_ComandoExpr(self, no, amb):
        self.avaliar(no.expr, amb)

    # -------------------------------------------------------- expressões
    def avaliar(self, no, amb):
        return getattr(self, f"_a_{type(no).__name__}")(no, amb)

    def _a_Literal(self, no, amb):
        return no.valor

    def _a_ListaLiteral(self, no, amb):
        return [self.avaliar(e, amb) for e in no.elementos]

    def _a_Variavel(self, no, amb):
        return amb.obter(no.nome, no)

    def _a_Logico(self, no, amb):
        esq = self.avaliar(no.esquerda, amb)
        if no.operador == "ou":
            return esq if verdadeiro(esq) else self.avaliar(no.direita, amb)
        return self.avaliar(no.direita, amb) if verdadeiro(esq) else esq

    def _a_Unario(self, no, amb):
        v = self.avaliar(no.operando, amb)
        if no.operador == "nao":
            return not verdadeiro(v)
        if not _eh_numero(v):
            raise ErroExecucao(f"'-' só se aplica a números, não a {tipo_de(v)}", no.linha, no.coluna)
        return -v

    def _a_Binario(self, no, amb):
        a = self.avaliar(no.esquerda, amb)
        b = self.avaliar(no.direita, amb)
        op = no.operador

        if op == "==":
            return _iguais(a, b)
        if op == "!=":
            return not _iguais(a, b)

        if op == "+":
            if _eh_numero(a) and _eh_numero(b):
                return a + b
            if isinstance(a, str) or isinstance(b, str):
                return para_texto(a) + para_texto(b)
            if isinstance(a, list) and isinstance(b, list):
                return a + b
        elif op == "*" and isinstance(a, str) and isinstance(b, int) and not isinstance(b, bool):
            return a * b
        elif op in ("-", "*", "/", "%") and _eh_numero(a) and _eh_numero(b):
            if op == "-":
                return a - b
            if op == "*":
                return a * b
            if b == 0:
                raise ErroExecucao("divisão por zero", no.linha, no.coluna)
            if op == "%":
                return a % b
            if isinstance(a, int) and isinstance(b, int) and a % b == 0:
                return a // b
            return a / b
        elif op in ("<", "<=", ">", ">="):
            if (_eh_numero(a) and _eh_numero(b)) or (isinstance(a, str) and isinstance(b, str)):
                return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]

        raise ErroExecucao(f"operação '{op}' inválida entre {tipo_de(a)} e {tipo_de(b)}",
                           no.linha, no.coluna)

    def _indice_valido(self, alvo, indice, no):
        if not isinstance(indice, int) or isinstance(indice, bool):
            raise ErroExecucao(f"o índice deve ser inteiro, não {tipo_de(indice)}", no.linha, no.coluna)
        if not -len(alvo) <= indice < len(alvo):
            raise ErroExecucao(f"índice {indice} fora dos limites (tamanho {len(alvo)})",
                               no.linha, no.coluna)
        return indice

    def _a_Indice(self, no, amb):
        alvo = self.avaliar(no.alvo, amb)
        indice = self.avaliar(no.indice, amb)
        if not isinstance(alvo, (list, str)):
            raise ErroExecucao(f"não é possível indexar {tipo_de(alvo)}", no.linha, no.coluna)
        return alvo[self._indice_valido(alvo, indice, no)]

    def _a_Chamada(self, no, amb):
        f = self.avaliar(no.funcao, amb)
        args = [self.avaliar(a, amb) for a in no.argumentos]
        if not isinstance(f, (Parabola, Nativa)):
            raise ErroExecucao(f"{tipo_de(f)} não é uma parábola para ser chamada", no.linha, no.coluna)
        return f.chamar(self, args, no)
