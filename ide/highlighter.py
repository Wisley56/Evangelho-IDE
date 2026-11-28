"""Realce de sintaxe da IDE — usa o próprio Lexer da linguagem Evangelho.

Reaproveitar o analisador léxico garante que a cor de cada palavra é
exatamente a classificação que o compilador dá a ela.
"""

from evangelho.builtins import NATIVAS
from evangelho.lexer import Lexer
from evangelho.tokens import TokenType as T

CATEGORIAS = {
    "estrutura": {T.GENESIS, T.APOCALIPSE, T.PARABOLA, T.BATIZAR, T.MANDAMENTO},
    "controle": {T.DISCERNIR, T.OU_ENTAO, T.SENAO, T.VIGIAI, T.MULTIPLICAI, T.DE, T.ATE,
                 T.PASSO, T.CONSUMADO, T.PERDOAI, T.RESSUSCITAR, T.TENTACAO, T.LIVRAI_NOS},
    "io": {T.PREGAR, T.OUVIR},
    "constante": {T.LUZ, T.TREVAS, T.NADA, T.NUMERO},
    "texto": {T.TEXTO},
    "logico": {T.E, T.OU, T.NAO},
}

TAGS = list(CATEGORIAS) + ["funcao", "nativa", "comentario"]


def realcar(widget):
    """Reaplica as tags de cor em todo o conteúdo do widget Text."""
    fonte = widget.get("1.0", "end-1c")
    lexer = Lexer(fonte)
    tokens, _ = lexer.analisar()

    for tag in TAGS:
        widget.tag_remove(tag, "1.0", "end")

    for i, tok in enumerate(tokens):
        if tok.tipo == T.FIM:
            break
        tag = None
        for nome, tipos in CATEGORIAS.items():
            if tok.tipo in tipos:
                tag = nome
                break
        if tok.tipo == T.IDENT:
            prox = tokens[i + 1] if i + 1 < len(tokens) else None
            if tok.lexema in NATIVAS:
                tag = "nativa"
            elif prox is not None and prox.tipo == T.ABRE_PAR:
                tag = "funcao"
        if tag:
            ini = f"{tok.linha}.{tok.coluna - 1}"
            widget.tag_add(tag, ini, f"{ini}+{len(tok.lexema)}c")

    for (l1, c1, l2, c2) in lexer.comentarios:
        widget.tag_add("comentario", f"{l1}.{c1 - 1}", f"{l2}.{c2 - 1}")
    if lexer.texto_aberto:
        l1, c1, l2, c2 = lexer.texto_aberto
        widget.tag_add("texto", f"{l1}.{c1 - 1}", f"{l2}.{c2 - 1}")
