"""Nós da Árvore Sintática Abstrata (AST) da linguagem Evangelho.

Todo nó guarda linha/coluna do token que o originou, para que as fases
seguintes (semântica e execução) consigam apontar erros no código-fonte.
"""

from dataclasses import dataclass, field


@dataclass
class No:
    linha: int
    coluna: int


# ----------------------------------------------------------------- programa
@dataclass
class Programa(No):
    declaracoes: list = field(default_factory=list)


# ------------------------------------------------------------- declarações
@dataclass
class DeclVar(No):
    nome: str
    valor: No


@dataclass
class DeclConst(No):
    nome: str
    valor: No


@dataclass
class DeclFuncao(No):
    nome: str
    parametros: list
    corpo: "Bloco"


# ----------------------------------------------------------------- comandos
@dataclass
class Bloco(No):
    declaracoes: list = field(default_factory=list)


@dataclass
class Pregar(No):
    valor: No


@dataclass
class Ouvir(No):
    nome: str


@dataclass
class Se(No):
    # ramos: lista de (condicao, bloco) — o primeiro é o 'discernir',
    # os demais são 'ou_entao'.
    ramos: list
    senao: "Bloco | None" = None


@dataclass
class Enquanto(No):
    condicao: No
    corpo: Bloco


@dataclass
class Para(No):
    variavel: str
    inicio: No
    fim: No
    passo: "No | None"
    corpo: Bloco


@dataclass
class Retorno(No):
    valor: "No | None"


@dataclass
class Consumado(No):   # break
    pass


@dataclass
class Perdoai(No):     # continue
    pass


@dataclass
class Tentacao(No):
    corpo: Bloco
    nome_erro: str
    tratador: Bloco


@dataclass
class Atribuicao(No):
    nome: str
    valor: No


@dataclass
class AtribuicaoIndice(No):
    alvo: No
    indice: No
    valor: No


@dataclass
class ComandoExpr(No):
    expr: No


# --------------------------------------------------------------- expressões
@dataclass
class Literal(No):
    valor: object


@dataclass
class ListaLiteral(No):
    elementos: list


@dataclass
class Variavel(No):
    nome: str


@dataclass
class Binario(No):
    esquerda: No
    operador: str
    direita: No


@dataclass
class Logico(No):
    esquerda: No
    operador: str  # 'e' | 'ou'
    direita: No


@dataclass
class Unario(No):
    operador: str  # '-' | 'nao'
    operando: No


@dataclass
class Chamada(No):
    funcao: No
    argumentos: list


@dataclass
class Indice(No):
    alvo: No
    indice: No
