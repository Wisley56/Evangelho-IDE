"""REPL (Read-Eval-Print Loop) da linguagem Evangelho.

Mantém o estado entre as entradas: variáveis e parábolas criadas continuam
existindo. Blocos com '{' abertos continuam na linha seguinte. Uma expressão
sozinha (sem ';') tem seu valor mostrado, como no console do Python.
"""

import random

from . import __version__, compilar, formatar_erro
from .ast_nodes import ComandoExpr
from .ast_printer import para_texto as ast_texto
from .builtins import VERSICULOS, para_texto
from .console import Cor, tabela_simbolos, tabela_tokens
from .errors import ErroExecucao
from .interpreter import Interpretador
from .lexer import tokenizar
from .semantic import escopo_global
from .tokens import TokenType as T

BANNER = r"""
           ✝
     ══════╬══════      EVANGELHO {versao}
           ║            "No princípio era o Verbo" (João 1:1)
           ║
           ║            Digite :ajuda para ver os comandos.
"""

AJUDA = """
Comandos do REPL:
  :ajuda              mostra esta ajuda
  :tokens <código>    mostra os tokens de um trecho
  :ast <código>       mostra a árvore sintática de um trecho
  :simbolos           mostra os símbolos declarados na sessão
  :carregar <arq.ev>  executa um arquivo dentro da sessão
  :versiculo          um versículo para o seu dia
  :limpar             esquece tudo o que foi batizado
  :sair               encerra (também: Ctrl+C ou Ctrl+Z)

Exemplos:
  batizar paes = 5;
  paes * 1000
  parabola dobro(x) { ressuscitar x * 2; }
  dobro(21)
"""


def _profundidade(codigo):
    """Quantos '{', '(' e '[' estão abertos (usando o próprio lexer)."""
    tokens, _ = tokenizar(codigo)
    d = 0
    for t in tokens:
        if t.tipo in (T.ABRE_CHAVE, T.ABRE_PAR, T.ABRE_COL):
            d += 1
        elif t.tipo in (T.FECHA_CHAVE, T.FECHA_PAR, T.FECHA_COL):
            d -= 1
    programa_aberto = any(t.tipo == T.GENESIS for t in tokens) and not any(
        t.tipo == T.APOCALIPSE for t in tokens)
    return d + (1 if programa_aberto else 0)


class SessaoRepl:
    def __init__(self, saida=print, entrada=None):
        self.saida = saida
        self.interp = Interpretador(saida=saida, entrada=entrada)
        self.escopo = escopo_global()
        self.todos_simbolos = []

    def avaliar(self, codigo):
        """Compila e executa um trecho mantendo o estado da sessão."""
        completo = codigo.lstrip().startswith("genesis")
        fonte = codigo
        c = compilar(fonte, trecho=not completo, escopo_global=self.escopo, repl=True)

        # expressão solta sem ';' -> tenta de novo com ';' e mostra o valor
        mostrar = False
        if not c.ok and not completo and not codigo.rstrip().endswith((";", "}")):
            fonte = codigo.rstrip() + ";"
            c2 = compilar(fonte, trecho=True, escopo_global=self.escopo, repl=True)
            if c2.ok:
                c = c2
                mostrar = (len(c.arvore.declaracoes) == 1
                           and isinstance(c.arvore.declaracoes[0], ComandoExpr))

        if not c.ok:
            for e in c.erros:
                self.saida(formatar_erro(e, fonte, cores=Cor.ativo))
            return
        self.todos_simbolos.extend(c.simbolos)
        try:
            if mostrar:
                valor = self.interp.avaliar(c.arvore.declaracoes[0].expr, self.interp.globais)
                if valor is not None:
                    self.saida(Cor.pintar(para_texto(valor), Cor.CIANO))
            else:
                self.interp.executar(c.arvore)
        except ErroExecucao as e:
            self.saida(formatar_erro(e, fonte, cores=Cor.ativo))

    def comando(self, linha):
        """Trata os comandos que começam com ':'. Devolve False para sair."""
        nome, _, resto = linha[1:].partition(" ")
        nome = nome.lower()
        if nome in ("sair", "q", "amem"):
            return False
        if nome == "ajuda":
            self.saida(AJUDA)
        elif nome == "tokens":
            tokens, erros = tokenizar(resto)
            self.saida(tabela_tokens(tokens))
            for e in erros:
                self.saida(formatar_erro(e, resto, cores=Cor.ativo))
        elif nome == "ast":
            c = compilar(resto if resto.rstrip().endswith((";", "}")) else resto + ";", trecho=True)
            self.saida(ast_texto(c.arvore))
        elif nome == "simbolos":
            self.saida(tabela_simbolos(self.todos_simbolos) if self.todos_simbolos
                       else "Nada foi batizado ainda.")
        elif nome == "carregar":
            try:
                with open(resto.strip(), encoding="utf-8") as f:
                    self.avaliar(f.read())
            except OSError as e:
                self.saida(Cor.pintar(f"Não foi possível abrir '{resto.strip()}': {e.strerror}", Cor.VERMELHO))
        elif nome == "versiculo":
            self.saida(Cor.pintar(random.choice(VERSICULOS), Cor.DOURADO))
        elif nome == "limpar":
            self.__init__(self.saida, self.interp.entrada)
            self.saida("Tudo foi feito novo. (Apocalipse 21:5)")
        else:
            self.saida(f"Comando desconhecido ':{nome}'. Digite :ajuda.")
        return True


def repl():
    print(Cor.pintar(BANNER.format(versao=__version__), Cor.DOURADO))
    sessao = SessaoRepl()
    prompt = Cor.pintar("✝ ", Cor.DOURADO) + Cor.pintar(">>> ", Cor.ROXO)
    continua = Cor.pintar("  ... ", Cor.CINZA)
    while True:
        try:
            linha = input(prompt)
        except (EOFError, KeyboardInterrupt):
            break
        if not linha.strip():
            continue
        if linha.strip().startswith(":"):
            if not sessao.comando(linha.strip()):
                break
            continue
        buffer = [linha]
        try:
            while _profundidade("\n".join(buffer)) > 0:
                mais = input(continua)
                if not mais.strip():
                    break  # linha vazia força a execução
                buffer.append(mais)
        except (EOFError, KeyboardInterrupt):
            print()
            continue
        sessao.avaliar("\n".join(buffer))
    print(Cor.pintar("\nAmém. Ide em paz! (Lucas 7:50)", Cor.DOURADO))
