"""Evangelho — uma linguagem de programação temática sobre a vida e os ensinamentos de Jesus.

Pipeline:  fonte -> Lexer -> tokens -> Parser -> AST -> Semântico -> Interpretador
"""

from dataclasses import dataclass, field

from .errors import ErroEvangelho, ErroExecucao, formatar_erro
from .interpreter import Interpretador
from .lexer import tokenizar
from .parser import analisar as analisar_sintaxe
from .semantic import analisar as analisar_semantica

__version__ = "1.0"


@dataclass
class Compilacao:
    fonte: str
    tokens: list = field(default_factory=list)
    arvore: object = None
    erros: list = field(default_factory=list)   # léxicos + sintáticos + semânticos
    simbolos: list = field(default_factory=list)

    @property
    def ok(self):
        return not self.erros


def compilar(fonte, trecho=False, escopo_global=None, repl=False):
    """Roda as fases de análise (léxica, sintática e semântica) sem executar."""
    c = Compilacao(fonte)
    # Cada fase só roda se a anterior não encontrou erros: assim o aluno vê
    # os erros da fase certa, sem cascatas causadas por fases anteriores.
    c.tokens, c.erros = tokenizar(fonte)
    if c.erros:
        return c
    c.arvore, c.erros = analisar_sintaxe(c.tokens, trecho=trecho)
    if c.erros:
        c.erros.sort(key=lambda e: (e.linha, e.coluna))
        return c
    erros_sem, analisador = analisar_semantica(c.arvore, escopo_global, repl)
    c.erros = erros_sem
    c.simbolos = analisador.tabela
    return c


def executar(fonte, saida=None, entrada=None):
    """Compila e executa. Devolve a Compilacao; erros de execução são levantados."""
    c = compilar(fonte)
    if c.ok:
        Interpretador(saida, entrada).executar(c.arvore)
    return c


__all__ = [
    "Compilacao", "compilar", "executar", "Interpretador", "ErroEvangelho",
    "ErroExecucao", "formatar_erro", "__version__",
]
