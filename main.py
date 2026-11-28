"""Ponto de entrada da linguagem Evangelho.

Uso:
    python main.py                         abre o REPL interativo
    python main.py programa.ev             compila e executa
    python main.py programa.ev --tokens    mostra também a tabela de tokens
    python main.py programa.ev --ast       mostra também a árvore sintática
    python main.py programa.ev --simbolos  mostra também a tabela de símbolos
    python main.py --ide [programa.ev]     abre a IDE gráfica
"""

import argparse
import sys

import evangelho as ev
from evangelho.ast_printer import para_texto
from evangelho.console import Cor, preparar_terminal, tabela_simbolos, tabela_tokens


def titulo(texto):
    print(Cor.pintar(f"\n══ {texto} ══", Cor.DOURADO, Cor.NEGRITO))


def rodar_arquivo(caminho, args):
    try:
        with open(caminho, encoding="utf-8") as f:
            fonte = f.read()
    except OSError as e:
        print(Cor.pintar(f"Não foi possível abrir '{caminho}': {e.strerror}", Cor.VERMELHO))
        return 2

    c = ev.compilar(fonte)

    if args.tokens:
        titulo("TOKENS (análise léxica)")
        print(tabela_tokens(c.tokens))
    if args.ast and c.arvore is not None:
        titulo("ÁRVORE SINTÁTICA (AST)")
        print(para_texto(c.arvore))
    if args.simbolos and c.simbolos:
        titulo("TABELA DE SÍMBOLOS")
        print(tabela_simbolos(c.simbolos))

    if not c.ok:
        titulo(f"{len(c.erros)} ERRO(S) ENCONTRADO(S)")
        for e in c.erros:
            print(ev.formatar_erro(e, fonte, cores=Cor.ativo))
            print()
        return 1

    if args.tokens or args.ast or args.simbolos:
        titulo("SAÍDA")
    try:
        ev.Interpretador().executar(c.arvore)
    except ev.ErroExecucao as e:
        print(ev.formatar_erro(e, fonte, cores=Cor.ativo))
        return 1
    except KeyboardInterrupt:
        print(Cor.pintar("\nExecução interrompida.", Cor.CINZA))
        return 130
    return 0


def main(argv=None):
    preparar_terminal()
    p = argparse.ArgumentParser(prog="evangelho", description="Interpretador da linguagem Evangelho")
    p.add_argument("arquivo", nargs="?", help="programa .ev a executar")
    p.add_argument("--tokens", action="store_true", help="mostra a tabela de tokens")
    p.add_argument("--ast", action="store_true", help="mostra a árvore sintática")
    p.add_argument("--simbolos", action="store_true", help="mostra a tabela de símbolos")
    p.add_argument("--ide", action="store_true", help="abre a IDE gráfica")
    p.add_argument("--sem-cores", action="store_true", help="desliga as cores do terminal")
    args = p.parse_args(argv)
    Cor.ativo = not args.sem_cores and sys.stdout.isatty()

    if args.ide:
        from ide.app import abrir_ide
        abrir_ide(args.arquivo)
        return 0
    if args.arquivo:
        return rodar_arquivo(args.arquivo, args)
    from evangelho.repl import repl
    repl()
    return 0


if __name__ == "__main__":
    sys.exit(main())
