"""Analisador léxico (scanner) da linguagem Evangelho.

Implementado à mão como um autômato: olhamos o caractere atual e decidimos
qual "estado" seguir (número, texto, identificador, operador, comentário).
Erros léxicos são acumulados para que vários possam ser mostrados de uma vez.
"""

from .errors import ErroLexico
from .tokens import KEYWORDS, KEYWORDS_ACENTUADAS, OPERADORES_DUPLOS, OPERADORES_SIMPLES, Token, TokenType

DIGITOS = "0123456789"


def _eh_digito(c):
    return c in DIGITOS


ESCAPES = {"n": "\n", "t": "\t", '"': '"', "\\": "\\"}


class Lexer:
    def __init__(self, fonte):
        self.fonte = fonte
        self.pos = 0
        self.linha = 1
        self.coluna = 1
        self.tokens = []
        self.erros = []
        self.texto_aberto = None
        self.comentarios = []  # (linha, coluna, linha_fim, coluna_fim) — usado pelo realce da IDE

    # ------------------------------------------------------------------ util
    def _atual(self):
        return self.fonte[self.pos] if self.pos < len(self.fonte) else "\0"

    def _proximo(self):
        return self.fonte[self.pos + 1] if self.pos + 1 < len(self.fonte) else "\0"

    def _avancar(self):
        c = self._atual()
        self.pos += 1
        if c == "\n":
            self.linha += 1
            self.coluna = 1
        else:
            self.coluna += 1
        return c

    def _fim(self):
        return self.pos >= len(self.fonte)

    def _emitir(self, tipo, lexema, valor, linha, coluna):
        self.tokens.append(Token(tipo, lexema, valor, linha, coluna))

    # -------------------------------------------------------------- principal
    def analisar(self):
        """Percorre o fonte inteiro e devolve (tokens, erros)."""
        while not self._fim():
            c = self._atual()
            linha, coluna = self.linha, self.coluna

            if c in " \t\r\n":
                self._avancar()
            elif c == "/" and self._proximo() == "/":
                self._comentario_linha()
            elif c == "/" and self._proximo() == "*":
                self._comentario_bloco(linha, coluna)
            elif _eh_digito(c):
                self._numero(linha, coluna)
            elif c == '"':
                self._texto(linha, coluna)
            elif c.isalpha() or c == "_":
                self._identificador(linha, coluna)
            elif c + self._proximo() in OPERADORES_DUPLOS:
                lex = self._avancar() + self._avancar()
                self._emitir(OPERADORES_DUPLOS[lex], lex, None, linha, coluna)
            elif c in OPERADORES_SIMPLES:
                self._avancar()
                self._emitir(OPERADORES_SIMPLES[c], c, None, linha, coluna)
            else:
                self._avancar()
                dica = " (use '!=' para diferente)" if c == "!" else ""
                self.erros.append(ErroLexico(f"caractere inválido '{c}'{dica}", linha, coluna))

        self._emitir(TokenType.FIM, "", None, self.linha, self.coluna)
        return self.tokens, self.erros

    # ---------------------------------------------------------------- estados
    def _comentario_linha(self):
        linha, coluna = self.linha, self.coluna
        while not self._fim() and self._atual() != "\n":
            self._avancar()
        self.comentarios.append((linha, coluna, self.linha, self.coluna))

    def _comentario_bloco(self, linha, coluna):
        self._avancar()
        self._avancar()
        while not self._fim():
            if self._atual() == "*" and self._proximo() == "/":
                self._avancar()
                self._avancar()
                self.comentarios.append((linha, coluna, self.linha, self.coluna))
                return
            self._avancar()
        self.comentarios.append((linha, coluna, self.linha, self.coluna))
        self.erros.append(ErroLexico("comentário '/*' aberto e nunca fechado com '*/'", linha, coluna))

    def _numero(self, linha, coluna):
        inicio = self.pos
        while _eh_digito(self._atual()):
            self._avancar()
        real = False
        if self._atual() == "." and _eh_digito(self._proximo()):
            real = True
            self._avancar()
            while _eh_digito(self._atual()):
                self._avancar()
        lexema = self.fonte[inicio:self.pos]
        if self._atual().isalpha() or self._atual() == "_":
            # ex.: 12apostolos -> identificador não pode começar com dígito
            while self._atual().isalnum() or self._atual() == "_":
                self._avancar()
            lexema = self.fonte[inicio:self.pos]
            self.erros.append(ErroLexico(
                f"'{lexema}' não é um número nem um identificador válido "
                "(identificadores não podem começar com dígito)", linha, coluna))
            return
        valor = float(lexema) if real else int(lexema)
        self._emitir(TokenType.NUMERO, lexema, valor, linha, coluna)

    def _texto(self, linha, coluna):
        inicio = self.pos
        self._avancar()  # aspas de abertura
        partes = []
        while not self._fim() and self._atual() != '"':
            if self._atual() == "\n":
                break
            if self._atual() == "\\":
                self._avancar()
                esc = self._atual()
                if esc in ESCAPES:
                    partes.append(ESCAPES[esc])
                    self._avancar()
                else:
                    self.erros.append(ErroLexico(
                        f"sequência de escape inválida '\\{esc}'", self.linha, self.coluna - 1))
                    self._avancar()
                continue
            partes.append(self._avancar())
        if self._atual() != '"':
            self.texto_aberto = (linha, coluna, self.linha, self.coluna)
            self.erros.append(ErroLexico("texto aberto com '\"' e nunca fechado", linha, coluna))
            return
        self._avancar()  # aspas de fechamento
        self._emitir(TokenType.TEXTO, self.fonte[inicio:self.pos], "".join(partes), linha, coluna)

    def _identificador(self, linha, coluna):
        inicio = self.pos
        while self._atual().isalnum() or self._atual() == "_":
            self._avancar()
        lexema = self.fonte[inicio:self.pos]
        tipo = KEYWORDS.get(lexema) or KEYWORDS_ACENTUADAS.get(lexema, TokenType.IDENT)
        self._emitir(tipo, lexema, None, linha, coluna)


def tokenizar(fonte):
    """Atalho: devolve (tokens, erros) para o fonte dado."""
    return Lexer(fonte).analisar()
