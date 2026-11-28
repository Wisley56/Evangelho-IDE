"""Converte a AST em uma árvore legível (texto com ├── ou estrutura para a IDE)."""

from dataclasses import fields

from . import ast_nodes as ast


def _valor_legivel(v):
    if v is True:
        return "luz"
    if v is False:
        return "trevas"
    if v is None:
        return "nada"
    return repr(v)


def rotulo(no):
    """Texto curto que descreve o nó (sem os filhos)."""
    nome = type(no).__name__
    if isinstance(no, ast.Literal):
        return f"Literal {_valor_legivel(no.valor)}"
    if isinstance(no, ast.Variavel):
        return f"Variavel {no.nome}"
    if isinstance(no, (ast.Binario, ast.Logico, ast.Unario)):
        return f"{nome} '{no.operador}'"
    if isinstance(no, (ast.DeclVar, ast.DeclConst, ast.Atribuicao)):
        return f"{nome} {no.nome}"
    if isinstance(no, ast.DeclFuncao):
        return f"DeclFuncao {no.nome}({', '.join(no.parametros)})"
    if isinstance(no, ast.Ouvir):
        return f"Ouvir {no.nome}"
    if isinstance(no, ast.Para):
        return f"Para {no.variavel}"
    if isinstance(no, ast.Tentacao):
        return f"Tentacao (livrai_nos {no.nome_erro})"
    return nome


def filhos(no):
    """Lista de (nome_do_campo, nó) com os filhos que também são nós."""
    resultado = []
    if isinstance(no, ast.Se):
        for i, (cond, bloco) in enumerate(no.ramos):
            chave = "discernir" if i == 0 else "ou_entao"
            resultado.append((f"{chave}.condicao", cond))
            resultado.append((f"{chave}.corpo", bloco))
        if no.senao is not None:
            resultado.append(("senao", no.senao))
        return resultado
    for f in fields(no):
        if f.name in ("linha", "coluna"):
            continue
        v = getattr(no, f.name)
        if isinstance(v, ast.No):
            resultado.append((f.name, v))
        elif isinstance(v, list):
            for item in v:
                if isinstance(item, ast.No):
                    resultado.append((f.name, item))
    return resultado


def para_texto(no):
    """Árvore no estilo do comando 'tree'."""
    linhas = [rotulo(no)]

    def visitar(n, prefixo):
        kids = filhos(n)
        for i, (campo, filho) in enumerate(kids):
            ultimo = i == len(kids) - 1
            ramo = "└── " if ultimo else "├── "
            linhas.append(f"{prefixo}{ramo}{campo}: {rotulo(filho)}")
            visitar(filho, prefixo + ("    " if ultimo else "│   "))

    visitar(no, "")
    return "\n".join(linhas)
