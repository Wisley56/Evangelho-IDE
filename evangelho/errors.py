"""Erros da linguagem Evangelho e formatação temática das mensagens.

Cada fase do compilador tem sua própria classe de erro. Todas guardam
linha/coluna para que o CLI, o REPL e a IDE apontem o local exato.
"""

import difflib

from .tokens import KEYWORDS


class ErroEvangelho(Exception):
    fase = "Erro"
    versiculo = ""

    def __init__(self, mensagem, linha=0, coluna=0, sugestao=None):
        super().__init__(mensagem)
        self.mensagem = mensagem
        self.linha = linha
        self.coluna = coluna
        self.sugestao = sugestao

    def __str__(self):
        return f"{self.fase} [{self.linha}:{self.coluna}]: {self.mensagem}"


class ErroLexico(ErroEvangelho):
    fase = "Erro Léxico"
    versiculo = '"Porque Deus não é Deus de confusão, mas de paz." (1 Coríntios 14:33)'


class ErroSintatico(ErroEvangelho):
    fase = "Erro Sintático"
    versiculo = '"Preparai o caminho do Senhor, endireitai as suas veredas." (Mateus 3:3)'


class ErroSemantico(ErroEvangelho):
    fase = "Erro Semântico"
    versiculo = '"Examinai tudo. Retende o bem." (1 Tessalonicenses 5:21)'


class ErroExecucao(ErroEvangelho):
    fase = "Erro de Execução"
    versiculo = '"Vigiai e orai, para que não entreis em tentação." (Mateus 26:41)'


def sugerir(nome, candidatos=()):
    """Sugere a palavra mais parecida entre palavras reservadas e candidatos."""
    opcoes = list(KEYWORDS) + list(candidatos)
    parecidos = difflib.get_close_matches(nome, opcoes, n=1, cutoff=0.7)
    return parecidos[0] if parecidos else None


def formatar_erro(erro, fonte=None, cores=False):
    """Monta a mensagem completa: cabeçalho, trecho do código, ^, sugestão e versículo."""
    vermelho, amarelo, ciano, cinza, reset = (
        ("\033[91m", "\033[93m", "\033[96m", "\033[90m", "\033[0m") if cores else ("",) * 5
    )
    linhas = [f"{vermelho}✝ {erro.fase}{reset} na linha {erro.linha}, coluna {erro.coluna}: {erro.mensagem}"]

    if fonte is not None and erro.linha >= 1:
        linhas_fonte = fonte.splitlines()
        if erro.linha <= len(linhas_fonte):
            texto = linhas_fonte[erro.linha - 1].replace("\t", " ")
            margem = f"{erro.linha:>4} | "
            linhas.append(f"{cinza}{margem}{reset}{texto}")
            linhas.append(" " * (len(margem) + max(erro.coluna - 1, 0)) + f"{vermelho}^{reset}")

    if erro.sugestao:
        linhas.append(f"{ciano}   Quis dizer '{erro.sugestao}'?{reset}")
    if erro.versiculo:
        linhas.append(f"{amarelo}   {erro.versiculo}{reset}")
    return "\n".join(linhas)
