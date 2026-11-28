"""Analisador sintático da linguagem Evangelho.

Descendente recursivo: cada regra da gramática (docs/gramatica.md) vira um
método. A precedência dos operadores sai da própria cadeia de chamadas:
ou -> e -> negacao -> igualdade -> relacional -> aditiva -> mult -> unario -> posfixo -> primario.

Recuperação de erros em modo pânico: ao achar um erro, registramos a mensagem,
descartamos tokens até um ponto seguro (';', '}' ou início de comando) e seguimos.
Assim um único processamento mostra vários erros sintáticos.
"""

from . import ast_nodes as ast
from .errors import ErroSintatico, sugerir
from .tokens import DESCRICAO, TokenType as T

INICIO_COMANDO = {
    T.BATIZAR, T.MANDAMENTO, T.PARABOLA, T.PREGAR, T.OUVIR, T.DISCERNIR,
    T.VIGIAI, T.MULTIPLICAI, T.RESSUSCITAR, T.CONSUMADO, T.PERDOAI,
    T.TENTACAO, T.APOCALIPSE,
}

OP_IGUALDADE = {T.IGUAL: "==", T.DIFERENTE: "!="}
OP_RELACIONAL = {T.MENOR: "<", T.MENOR_IGUAL: "<=", T.MAIOR: ">", T.MAIOR_IGUAL: ">="}
OP_ADITIVO = {T.MAIS: "+", T.MENOS: "-"}
OP_MULT = {T.VEZES: "*", T.DIVIDE: "/", T.RESTO: "%"}


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0
        self.erros = []
        self.profundidade = 0  # quantos '{' estão abertos

    # ================================================================= util
    def _atual(self):
        return self.tokens[self.pos]

    def _anterior(self):
        return self.tokens[self.pos - 1] if self.pos > 0 else self.tokens[0]

    def _espiar(self, n=1):
        i = min(self.pos + n, len(self.tokens) - 1)
        return self.tokens[i]

    def _verifica(self, *tipos):
        return self._atual().tipo in tipos

    def _avancar(self):
        tok = self._atual()
        if tok.tipo != T.FIM:
            self.pos += 1
        return tok

    def _casa(self, *tipos):
        if self._verifica(*tipos):
            return self._avancar()
        return None

    def _erro(self, mensagem, tok=None, sugestao=None):
        tok = tok or self._atual()
        return ErroSintatico(mensagem, tok.linha, tok.coluna, sugestao)

    def _consumir(self, tipo, contexto):
        if self._verifica(tipo):
            return self._avancar()
        achou = self._atual()
        achou_desc = f"'{achou.lexema}'" if achou.lexema else DESCRICAO[achou.tipo]
        msg = f"esperava {DESCRICAO[tipo]} {contexto}, mas encontrou {achou_desc}"
        if tipo == T.PONTO_VIRGULA and self.pos > 0 and achou.linha > self._anterior().linha:
            # Recuperação por inserção: o ';' faltou no fim da linha anterior.
            # Registramos o erro e seguimos como se ele estivesse lá.
            ant = self._anterior()
            self.erros.append(ErroSintatico(msg, ant.linha, ant.coluna + len(ant.lexema)))
            return ant
        if tipo == T.PONTO_VIRGULA and self.pos > 0:
            # aponta para logo depois do token anterior: é lá que faltou o ';'
            ant = self._anterior()
            erro = ErroSintatico(msg, ant.linha, ant.coluna + len(ant.lexema))
        else:
            erro = self._erro(msg)
        raise erro

    def _esperar(self, tipo, contexto):
        """Como _consumir, mas se o token faltar apenas registra o erro e segue
        (recuperação por inserção), evitando uma cascata de erros."""
        try:
            return self._consumir(tipo, contexto)
        except ErroSintatico as e:
            self.erros.append(e)
            return None

    def _condicao(self, kw):
        """'(' expr ')' tolerante: aceita a condição mesmo sem os parênteses."""
        abriu = self._esperar(T.ABRE_PAR, f"após '{kw}'") is not None
        cond = self._expressao()
        if abriu:
            self._esperar(T.FECHA_PAR, f"após a condição do '{kw}'")
        else:
            self._casa(T.FECHA_PAR)  # um único erro basta para os dois parênteses
        return cond

    def _sincronizar(self):
        """Modo pânico: descarta tokens até um ponto seguro para recomeçar."""
        if self._verifica(T.FECHA_CHAVE) and self.profundidade > 0:
            return  # deixa o bloco atual se fechar
        self._avancar()
        while not self._verifica(T.FIM):
            if self._anterior().tipo == T.PONTO_VIRGULA:
                return
            if self._verifica(*INICIO_COMANDO):
                return
            if self._verifica(T.FECHA_CHAVE) and self.profundidade > 0:
                return
            self._avancar()

    # ============================================================= programa
    def programa(self):
        """programa = "genesis" { declaracao } "apocalipse" ;"""
        inicio = self._atual()
        if not self._casa(T.GENESIS):
            self.erros.append(self._erro(
                "todo programa deve começar com 'genesis' (\"No princípio...\")"))
        decls = []
        while not self._verifica(T.APOCALIPSE, T.FIM):
            d = self._declaracao_segura()
            if d is not None:
                decls.append(d)
        if not self._casa(T.APOCALIPSE):
            self.erros.append(self._erro(
                "faltou 'apocalipse' para encerrar o programa"))
        elif not self._verifica(T.FIM):
            self.erros.append(self._erro(
                f"nada pode vir depois de 'apocalipse', mas encontrou '{self._atual().lexema}'"))
        return ast.Programa(inicio.linha, inicio.coluna, decls)

    def trecho(self):
        """Usado pelo REPL: uma sequência de declarações sem genesis/apocalipse."""
        inicio = self._atual()
        decls = []
        while not self._verifica(T.FIM):
            d = self._declaracao_segura()
            if d is not None:
                decls.append(d)
        return ast.Programa(inicio.linha, inicio.coluna, decls)

    def _declaracao_segura(self):
        try:
            return self._declaracao()
        except ErroSintatico as e:
            self.erros.append(e)
            self._sincronizar()
            return None

    # ========================================================= declarações
    def _declaracao(self):
        if self._casa(T.BATIZAR):
            return self._decl_var()
        if self._casa(T.MANDAMENTO):
            return self._decl_const()
        if self._casa(T.PARABOLA):
            return self._decl_funcao()
        return self._comando()

    def _decl_var(self):
        """var_decl = "batizar" IDENT "=" expr ";" ;"""
        kw = self._anterior()
        nome = self._consumir(T.IDENT, "após 'batizar' (o nome do batizado)")
        self._consumir(T.ATRIBUI, f"após o nome '{nome.lexema}'")
        valor = self._expressao()
        self._consumir(T.PONTO_VIRGULA, "ao fim da declaração")
        return ast.DeclVar(kw.linha, kw.coluna, nome.lexema, valor)

    def _decl_const(self):
        """const_decl = "mandamento" IDENT "=" expr ";" ;"""
        kw = self._anterior()
        nome = self._consumir(T.IDENT, "após 'mandamento'")
        self._consumir(T.ATRIBUI, f"após o nome '{nome.lexema}' (mandamentos precisam de valor)")
        valor = self._expressao()
        self._consumir(T.PONTO_VIRGULA, "ao fim do mandamento")
        return ast.DeclConst(kw.linha, kw.coluna, nome.lexema, valor)

    def _decl_funcao(self):
        """func_decl = "parabola" IDENT "(" [ params ] ")" bloco ;"""
        kw = self._anterior()
        nome = self._consumir(T.IDENT, "após 'parabola' (o nome da parábola)")
        self._consumir(T.ABRE_PAR, f"após o nome '{nome.lexema}'")
        params = []
        if not self._verifica(T.FECHA_PAR):
            params.append(self._consumir(T.IDENT, "como parâmetro").lexema)
            while self._casa(T.VIRGULA):
                params.append(self._consumir(T.IDENT, "como parâmetro após ','").lexema)
        self._consumir(T.FECHA_PAR, "para fechar os parâmetros")
        corpo = self._bloco(f"para iniciar o corpo da parábola '{nome.lexema}'")
        return ast.DeclFuncao(kw.linha, kw.coluna, nome.lexema, params, corpo)

    # ============================================================ comandos
    def _comando(self):
        tok = self._atual()
        if self._casa(T.PREGAR):
            valor = self._expressao()
            self._consumir(T.PONTO_VIRGULA, "após a pregação")
            return ast.Pregar(tok.linha, tok.coluna, valor)
        if self._casa(T.OUVIR):
            nome = self._consumir(T.IDENT, "após 'ouvir' (quem tem ouvidos, ouça)")
            self._consumir(T.PONTO_VIRGULA, "após 'ouvir'")
            return ast.Ouvir(tok.linha, tok.coluna, nome.lexema)
        if self._casa(T.DISCERNIR):
            return self._se(tok)
        if self._casa(T.VIGIAI):
            cond = self._condicao("vigiai")
            corpo = self._bloco("para o corpo do 'vigiai'")
            return ast.Enquanto(tok.linha, tok.coluna, cond, corpo)
        if self._casa(T.MULTIPLICAI):
            return self._para(tok)
        if self._casa(T.RESSUSCITAR):
            valor = None if self._verifica(T.PONTO_VIRGULA) else self._expressao()
            self._consumir(T.PONTO_VIRGULA, "após 'ressuscitar'")
            return ast.Retorno(tok.linha, tok.coluna, valor)
        if self._casa(T.CONSUMADO):
            self._consumir(T.PONTO_VIRGULA, "após 'consumado'")
            return ast.Consumado(tok.linha, tok.coluna)
        if self._casa(T.PERDOAI):
            self._consumir(T.PONTO_VIRGULA, "após 'perdoai'")
            return ast.Perdoai(tok.linha, tok.coluna)
        if self._casa(T.TENTACAO):
            return self._tentacao(tok)
        if self._verifica(T.ABRE_CHAVE):
            return self._bloco("")
        if self._verifica(T.FECHA_CHAVE):
            raise self._erro("'}' sobrando: não há bloco aberto para fechar")
        if self._verifica(T.OU_ENTAO, T.SENAO):
            raise self._erro(f"'{tok.lexema}' sem um 'discernir' antes")
        if self._verifica(T.LIVRAI_NOS):
            raise self._erro("'livrai_nos' sem uma 'tentacao' antes")
        return self._atribuicao_ou_expr()

    def _se(self, kw):
        """se = "discernir" "(" expr ")" bloco { "ou_entao" ... } [ "senao" bloco ] ;"""
        ramos = []
        cond = self._condicao("discernir")
        ramos.append((cond, self._bloco("após a condição do 'discernir'")))
        while self._casa(T.OU_ENTAO):
            cond = self._condicao("ou_entao")
            ramos.append((cond, self._bloco("após a condição do 'ou_entao'")))
        senao = self._bloco("após 'senao'") if self._casa(T.SENAO) else None
        return ast.Se(kw.linha, kw.coluna, ramos, senao)

    def _para(self, kw):
        """para = "multiplicai" IDENT "de" expr "ate" expr [ "passo" expr ] bloco ;"""
        var = self._consumir(T.IDENT, "após 'multiplicai' (a variável do laço)")
        self._esperar(T.DE, f"após '{var.lexema}' (ex.: multiplicai i de 1 ate 5)")
        inicio = self._expressao()
        self._esperar(T.ATE, "após o valor inicial")
        fim = self._expressao()
        passo = self._expressao() if self._casa(T.PASSO) else None
        corpo = self._bloco("para o corpo do 'multiplicai'")
        return ast.Para(kw.linha, kw.coluna, var.lexema, inicio, fim, passo, corpo)

    def _tentacao(self, kw):
        """tentacao = "tentacao" bloco "livrai_nos" "(" IDENT ")" bloco ;"""
        corpo = self._bloco("após 'tentacao'")
        self._consumir(T.LIVRAI_NOS, "após o bloco da 'tentacao' (\"...mas livrai-nos do mal\")")
        self._consumir(T.ABRE_PAR, "após 'livrai_nos'")
        nome = self._consumir(T.IDENT, "para nomear o mal capturado")
        self._consumir(T.FECHA_PAR, "após o nome do mal")
        tratador = self._bloco("para tratar o mal")
        return ast.Tentacao(kw.linha, kw.coluna, corpo, nome.lexema, tratador)

    def _bloco(self, contexto):
        """bloco = "{" { declaracao } "}" ;"""
        abre = self._consumir(T.ABRE_CHAVE, contexto or "para abrir o bloco")
        self.profundidade += 1
        decls = []
        try:
            while not self._verifica(T.FECHA_CHAVE, T.FIM, T.APOCALIPSE):
                d = self._declaracao_segura()
                if d is not None:
                    decls.append(d)
        finally:
            self.profundidade -= 1
        if not self._casa(T.FECHA_CHAVE):
            self.erros.append(ErroSintatico(
                f"o bloco aberto na linha {abre.linha} nunca foi fechado com '}}'",
                abre.linha, abre.coluna))
        return ast.Bloco(abre.linha, abre.coluna, decls)

    def _atribuicao_ou_expr(self):
        """atrib_ou_expr = alvo "=" expr ";" | expr ";" ;"""
        inicio = self._atual()
        expr = self._expressao()
        if self._casa(T.ATRIBUI):
            igual = self._anterior()
            valor = self._expressao()
            self._consumir(T.PONTO_VIRGULA, "após a atribuição")
            if isinstance(expr, ast.Variavel):
                return ast.Atribuicao(expr.linha, expr.coluna, expr.nome, valor)
            if isinstance(expr, ast.Indice):
                return ast.AtribuicaoIndice(expr.linha, expr.coluna, expr.alvo, expr.indice, valor)
            raise ErroSintatico("só é possível atribuir a uma variável ou a uma posição de lista",
                                igual.linha, igual.coluna)
        if not self._verifica(T.PONTO_VIRGULA) and isinstance(expr, ast.Variavel):
            # ex.: 'pregr "oi";' -> provavelmente uma palavra reservada digitada errado
            sug = sugerir(expr.nome)
            if sug:
                raise ErroSintatico(f"'{expr.nome}' não é um comando conhecido",
                                    inicio.linha, inicio.coluna, sug)
        self._consumir(T.PONTO_VIRGULA, "ao fim do comando")
        return ast.ComandoExpr(inicio.linha, inicio.coluna, expr)

    # ========================================================== expressões
    def _expressao(self):
        return self._ou()

    def _ou(self):
        expr = self._e()
        while self._casa(T.OU):
            op = self._anterior()
            expr = ast.Logico(op.linha, op.coluna, expr, "ou", self._e())
        return expr

    def _e(self):
        expr = self._negacao()
        while self._casa(T.E):
            op = self._anterior()
            expr = ast.Logico(op.linha, op.coluna, expr, "e", self._negacao())
        return expr

    def _negacao(self):
        if self._casa(T.NAO):
            op = self._anterior()
            return ast.Unario(op.linha, op.coluna, "nao", self._negacao())
        return self._igualdade()

    def _binaria(self, proximo, tabela):
        expr = proximo()
        while self._atual().tipo in tabela:
            op = self._avancar()
            expr = ast.Binario(op.linha, op.coluna, expr, tabela[op.tipo], proximo())
        return expr

    def _igualdade(self):
        return self._binaria(self._relacional, OP_IGUALDADE)

    def _relacional(self):
        return self._binaria(self._aditiva, OP_RELACIONAL)

    def _aditiva(self):
        return self._binaria(self._mult, OP_ADITIVO)

    def _mult(self):
        return self._binaria(self._unario, OP_MULT)

    def _unario(self):
        if self._casa(T.MENOS):
            op = self._anterior()
            return ast.Unario(op.linha, op.coluna, "-", self._unario())
        return self._posfixo()

    def _posfixo(self):
        expr = self._primario()
        while True:
            if self._casa(T.ABRE_PAR):
                par = self._anterior()
                args = self._argumentos(T.FECHA_PAR)
                self._consumir(T.FECHA_PAR, "para fechar a chamada")
                expr = ast.Chamada(par.linha, par.coluna, expr, args)
            elif self._casa(T.ABRE_COL):
                col = self._anterior()
                indice = self._expressao()
                self._consumir(T.FECHA_COL, "após o índice")
                expr = ast.Indice(col.linha, col.coluna, expr, indice)
            else:
                return expr

    def _argumentos(self, fechamento):
        args = []
        if not self._verifica(fechamento):
            args.append(self._expressao())
            while self._casa(T.VIRGULA):
                args.append(self._expressao())
        return args

    def _primario(self):
        tok = self._atual()
        if self._casa(T.NUMERO, T.TEXTO):
            return ast.Literal(tok.linha, tok.coluna, tok.valor)
        if self._casa(T.LUZ):
            return ast.Literal(tok.linha, tok.coluna, True)
        if self._casa(T.TREVAS):
            return ast.Literal(tok.linha, tok.coluna, False)
        if self._casa(T.NADA):
            return ast.Literal(tok.linha, tok.coluna, None)
        if self._casa(T.IDENT):
            return ast.Variavel(tok.linha, tok.coluna, tok.lexema)
        if self._casa(T.ABRE_PAR):
            expr = self._expressao()
            self._consumir(T.FECHA_PAR, "para fechar o parêntese")
            return expr
        if self._casa(T.ABRE_COL):
            elems = self._argumentos(T.FECHA_COL)
            self._consumir(T.FECHA_COL, "para fechar a lista")
            return ast.ListaLiteral(tok.linha, tok.coluna, elems)
        desc = f"'{tok.lexema}'" if tok.lexema else DESCRICAO[tok.tipo]
        raise self._erro(f"esperava uma expressão, mas encontrou {desc}")


def analisar(tokens, trecho=False):
    """Atalho: devolve (ast, erros)."""
    p = Parser(tokens)
    arvore = p.trecho() if trecho else p.programa()
    return arvore, p.erros
