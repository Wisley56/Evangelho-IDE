"""Definição dos tokens da linguagem Evangelho.

Cada token carrega seu tipo, o lexema exato lido do fonte, o valor já
convertido (para números e textos) e a posição (linha/coluna, a partir de 1).
"""

from dataclasses import dataclass
from enum import Enum, auto


class TokenType(Enum):
    # --- Estrutura do programa ---
    GENESIS = auto()        # início do programa
    APOCALIPSE = auto()     # fim do programa

    # --- Declarações ---
    BATIZAR = auto()        # variável
    MANDAMENTO = auto()     # constante
    PARABOLA = auto()       # função

    # --- Comandos ---
    PREGAR = auto()         # imprimir
    OUVIR = auto()          # ler entrada
    DISCERNIR = auto()      # se
    OU_ENTAO = auto()       # senão se
    SENAO = auto()          # senão
    VIGIAI = auto()         # enquanto
    MULTIPLICAI = auto()    # para
    DE = auto()
    ATE = auto()
    PASSO = auto()
    CONSUMADO = auto()      # break
    PERDOAI = auto()        # continue
    RESSUSCITAR = auto()    # return
    TENTACAO = auto()       # try
    LIVRAI_NOS = auto()     # catch

    # --- Literais ---
    LUZ = auto()            # verdadeiro
    TREVAS = auto()         # falso
    NADA = auto()           # nulo
    NUMERO = auto()
    TEXTO = auto()
    IDENT = auto()

    # --- Operadores lógicos (palavras) ---
    E = auto()
    OU = auto()
    NAO = auto()

    # --- Operadores ---
    MAIS = auto()           # +
    MENOS = auto()          # -
    VEZES = auto()          # *
    DIVIDE = auto()         # /
    RESTO = auto()          # %
    ATRIBUI = auto()        # =
    IGUAL = auto()          # ==
    DIFERENTE = auto()      # !=
    MENOR = auto()          # <
    MENOR_IGUAL = auto()    # <=
    MAIOR = auto()          # >
    MAIOR_IGUAL = auto()    # >=

    # --- Delimitadores ---
    ABRE_PAR = auto()       # (
    FECHA_PAR = auto()      # )
    ABRE_CHAVE = auto()     # {
    FECHA_CHAVE = auto()    # }
    ABRE_COL = auto()       # [
    FECHA_COL = auto()      # ]
    VIRGULA = auto()        # ,
    PONTO_VIRGULA = auto()  # ;

    FIM = auto()            # fim do arquivo (EOF)


# Palavras reservadas: lexema -> tipo
KEYWORDS = {
    "genesis": TokenType.GENESIS,
    "apocalipse": TokenType.APOCALIPSE,
    "batizar": TokenType.BATIZAR,
    "mandamento": TokenType.MANDAMENTO,
    "parabola": TokenType.PARABOLA,
    "pregar": TokenType.PREGAR,
    "ouvir": TokenType.OUVIR,
    "discernir": TokenType.DISCERNIR,
    "ou_entao": TokenType.OU_ENTAO,
    "senao": TokenType.SENAO,
    "vigiai": TokenType.VIGIAI,
    "multiplicai": TokenType.MULTIPLICAI,
    "de": TokenType.DE,
    "ate": TokenType.ATE,
    "passo": TokenType.PASSO,
    "consumado": TokenType.CONSUMADO,
    "perdoai": TokenType.PERDOAI,
    "ressuscitar": TokenType.RESSUSCITAR,
    "tentacao": TokenType.TENTACAO,
    "livrai_nos": TokenType.LIVRAI_NOS,
    "luz": TokenType.LUZ,
    "trevas": TokenType.TREVAS,
    "nada": TokenType.NADA,
    "e": TokenType.E,
    "ou": TokenType.OU,
    "nao": TokenType.NAO,
}

# Grafias acentuadas também são aceitas (ex.: "tentação", "senão", "até").
KEYWORDS_ACENTUADAS = {
    "gênesis": TokenType.GENESIS,
    "parábola": TokenType.PARABOLA,
    "senão": TokenType.SENAO,
    "ou_então": TokenType.OU_ENTAO,
    "até": TokenType.ATE,
    "tentação": TokenType.TENTACAO,
    "não": TokenType.NAO,
}

# Operadores de dois caracteres têm prioridade sobre os de um (maior casamento).
OPERADORES_DUPLOS = {
    "==": TokenType.IGUAL,
    "!=": TokenType.DIFERENTE,
    "<=": TokenType.MENOR_IGUAL,
    ">=": TokenType.MAIOR_IGUAL,
}

OPERADORES_SIMPLES = {
    "+": TokenType.MAIS,
    "-": TokenType.MENOS,
    "*": TokenType.VEZES,
    "/": TokenType.DIVIDE,
    "%": TokenType.RESTO,
    "=": TokenType.ATRIBUI,
    "<": TokenType.MENOR,
    ">": TokenType.MAIOR,
    "(": TokenType.ABRE_PAR,
    ")": TokenType.FECHA_PAR,
    "{": TokenType.ABRE_CHAVE,
    "}": TokenType.FECHA_CHAVE,
    "[": TokenType.ABRE_COL,
    "]": TokenType.FECHA_COL,
    ",": TokenType.VIRGULA,
    ";": TokenType.PONTO_VIRGULA,
}

# Descrição legível de cada tipo, usada nas mensagens de erro.
DESCRICAO = {tipo: f"'{lex}'" for lex, tipo in KEYWORDS.items()}
DESCRICAO.update({tipo: f"'{lex}'" for lex, tipo in OPERADORES_DUPLOS.items()})
DESCRICAO.update({tipo: f"'{lex}'" for lex, tipo in OPERADORES_SIMPLES.items()})
DESCRICAO.update({
    TokenType.NUMERO: "um número",
    TokenType.TEXTO: "um texto",
    TokenType.IDENT: "um identificador",
    TokenType.FIM: "o fim do arquivo",
})


@dataclass(frozen=True)
class Token:
    tipo: TokenType
    lexema: str
    valor: object
    linha: int
    coluna: int

    def __str__(self):
        return f"<{self.tipo.name}, {self.lexema!r}, {self.linha}:{self.coluna}>"
