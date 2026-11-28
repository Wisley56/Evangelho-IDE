"""Funções nativas da linguagem Evangelho e o banco de versículos."""

import math
import random

from .errors import ErroExecucao

VERSICULOS = [
    "No princípio era o Verbo, e o Verbo estava com Deus, e o Verbo era Deus. (João 1:1)",
    "Eu sou o caminho, e a verdade, e a vida. (João 14:6)",
    "Eu sou a luz do mundo. (João 8:12)",
    "Amai-vos uns aos outros, como eu vos amei. (João 15:12)",
    "Bem-aventurados os pacificadores, porque eles serão chamados filhos de Deus. (Mateus 5:9)",
    "Vinde a mim, todos os que estais cansados e oprimidos, e eu vos aliviarei. (Mateus 11:28)",
    "Pedi, e dar-se-vos-á; buscai, e encontrareis; batei, e abrir-se-vos-á. (Mateus 7:7)",
    "Vós sois o sal da terra. (Mateus 5:13)",
    "Porque Deus amou o mundo de tal maneira que deu o seu Filho unigênito. (João 3:16)",
    "Eu sou o pão da vida. (João 6:35)",
    "Eu sou o bom pastor. (João 10:11)",
    "Eu sou a ressurreição e a vida. (João 11:25)",
    "Está consumado. (João 19:30)",
    "Ele não está aqui, porque já ressuscitou. (Mateus 28:6)",
    "Quem tem ouvidos para ouvir, ouça. (Mateus 11:15)",
    "Conhecereis a verdade, e a verdade vos libertará. (João 8:32)",
]


def para_texto(v):
    """Representação de um valor da linguagem como texto."""
    if v is True:
        return "luz"
    if v is False:
        return "trevas"
    if v is None:
        return "nada"
    if isinstance(v, float):
        return str(int(v)) if v.is_integer() and abs(v) < 1e15 else repr(v)
    if isinstance(v, list):
        return "[" + ", ".join(_repr_item(x) for x in v) + "]"
    if callable(getattr(v, "chamar", None)):
        return f"<parabola {v.nome}>"
    return str(v)


def _repr_item(v):
    return f'"{v}"' if isinstance(v, str) else para_texto(v)


def tipo_de(v):
    if isinstance(v, bool):
        return "verdade"
    if isinstance(v, (int, float)):
        return "número"
    if isinstance(v, str):
        return "texto"
    if isinstance(v, list):
        return "lista"
    if v is None:
        return "nada"
    return "parábola"


# --------------------------------------------------------------- nativas
# Cada nativa recebe (args, no) — 'no' serve para localizar erros.

def _tamanho(args, no):
    v = args[0]
    if not isinstance(v, (str, list)):
        raise ErroExecucao(f"tamanho() espera texto ou lista, recebeu {tipo_de(v)}", no.linha, no.coluna)
    return len(v)


def _texto(args, no):
    return para_texto(args[0])


def _numero(args, no):
    v = args[0]
    if isinstance(v, bool):
        return 1 if v else 0
    if isinstance(v, (int, float)):
        return v
    try:
        s = str(v).strip().replace(",", ".")
        return float(s) if "." in s else int(s)
    except ValueError:
        raise ErroExecucao(f"não consigo converter {_repr_item(v)} em número", no.linha, no.coluna)


def _acrescentar(args, no):
    lista, valor = args
    if not isinstance(lista, list):
        raise ErroExecucao(f"acrescentar() espera uma lista, recebeu {tipo_de(lista)}", no.linha, no.coluna)
    lista.append(valor)
    return None


def _remover(args, no):
    lista, i = args
    if not isinstance(lista, list) or not isinstance(i, int) or isinstance(i, bool):
        raise ErroExecucao("remover() espera (lista, índice inteiro)", no.linha, no.coluna)
    if not -len(lista) <= i < len(lista):
        raise ErroExecucao(f"índice {i} fora da lista de tamanho {len(lista)}", no.linha, no.coluna)
    return lista.pop(i)


def _aleatorio(args, no):
    a, b = args
    if not all(isinstance(x, int) and not isinstance(x, bool) for x in (a, b)):
        raise ErroExecucao("aleatorio() espera dois números inteiros", no.linha, no.coluna)
    return random.randint(min(a, b), max(a, b))


def _raiz(args, no):
    v = args[0]
    if not isinstance(v, (int, float)) or isinstance(v, bool) or v < 0:
        raise ErroExecucao("raiz() espera um número não negativo", no.linha, no.coluna)
    r = math.sqrt(v)
    return int(r) if r.is_integer() else r


def _arredondar(args, no):
    v = args[0]
    casas = args[1] if len(args) > 1 else 0
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise ErroExecucao("arredondar() espera um número", no.linha, no.coluna)
    r = round(v, casas)
    return int(r) if casas == 0 else r


def _evangelho_do_dia(args, no):
    """evangelho_do_dia()            -> Evangelho de hoje
       evangelho_do_dia(dia, mes)    -> do ano atual
       evangelho_do_dia(dia, mes, ano)"""
    import datetime as dt

    from .liturgia import obter_evangelho

    if not all(isinstance(a, int) and not isinstance(a, bool) for a in args):
        raise ErroExecucao("evangelho_do_dia() espera números inteiros (dia, mes, ano)", no.linha, no.coluna)
    hoje = dt.date.today()
    if len(args) == 1:
        raise ErroExecucao("evangelho_do_dia() espera nenhum argumento, (dia, mes) ou (dia, mes, ano)",
                           no.linha, no.coluna)
    try:
        data = dt.date(args[2] if len(args) == 3 else hoje.year, args[1], args[0]) if args else hoje
    except ValueError:
        raise ErroExecucao("data inválida em evangelho_do_dia()", no.linha, no.coluna)
    return obter_evangelho(data)


def _tipo(args, no):
    return tipo_de(args[0])


# nome -> (função, mínimo de argumentos, máximo de argumentos, descrição)
NATIVAS = {
    "tamanho": (_tamanho, 1, 1, "tamanho(texto|lista) -> número"),
    "texto": (_texto, 1, 1, "texto(valor) -> texto"),
    "numero": (_numero, 1, 1, "numero(texto) -> número"),
    "tipo": (_tipo, 1, 1, "tipo(valor) -> texto com o nome do tipo"),
    "acrescentar": (_acrescentar, 2, 2, "acrescentar(lista, valor) -> nada"),
    "remover": (_remover, 2, 2, "remover(lista, índice) -> valor removido"),
    "aleatorio": (_aleatorio, 2, 2, "aleatorio(a, b) -> inteiro entre a e b"),
    "raiz": (_raiz, 1, 1, "raiz(n) -> raiz quadrada"),
    "arredondar": (_arredondar, 1, 2, "arredondar(n[, casas]) -> número"),
    "evangelho_do_dia": (_evangelho_do_dia, 0, 3,
                         "evangelho_do_dia([dia, mes[, ano]]) -> o Evangelho da liturgia do dia"),
}
