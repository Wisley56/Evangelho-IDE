"""Utilidades de terminal: cores ANSI, UTF-8 no Windows e tabelas de tokens/símbolos."""

import os
import sys


def preparar_terminal():
    """Garante UTF-8 e ativa as cores ANSI no console do Windows."""
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if os.name == "nt":
        os.system("")  # truque conhecido que liga o modo VT100 no cmd/PowerShell


class Cor:
    ativo = True
    DOURADO = "\033[93m"
    ROXO = "\033[95m"
    CIANO = "\033[96m"
    VERDE = "\033[92m"
    VERMELHO = "\033[91m"
    CINZA = "\033[90m"
    NEGRITO = "\033[1m"
    RESET = "\033[0m"

    @classmethod
    def pintar(cls, texto, *cores):
        if not cls.ativo:
            return texto
        return "".join(cores) + texto + cls.RESET


def tabela_tokens(tokens):
    linhas = [f"{'#':>4}  {'TIPO':<14} {'LEXEMA':<24} {'LINHA:COL':>9}", "-" * 56]
    for i, t in enumerate(tokens, 1):
        lex = t.lexema if t.lexema else "<EOF>"
        if len(lex) > 24:
            lex = lex[:21] + "..."
        linhas.append(f"{i:>4}  {t.tipo.name:<14} {lex:<24} {t.linha:>5}:{t.coluna:<3}")
    return "\n".join(linhas)


def tabela_simbolos(simbolos):
    linhas = [f"{'NOME':<20} {'CATEGORIA':<12} {'ESCOPO':<26} {'LINHA':>5}", "-" * 66]
    for s in simbolos:
        linhas.append(f"{s.nome:<20} {s.categoria:<12} {s.escopo:<26} {s.linha:>5}")
    return "\n".join(linhas)
