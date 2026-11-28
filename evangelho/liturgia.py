"""Busca do Evangelho do dia na API pública de Liturgia Diária.

API: https://liturgia.up.railway.app/v2/  (projeto github.com/Dancrf/liturgia-diaria)

Salvaguardas para funcionar sem rede:
  1. tempo limite curto e novas tentativas na requisição;
  2. cache em memória (a mesma data não é buscada duas vezes na execução);
  3. cache em disco (~/.evangelho/cache_liturgia.json) com as leituras já baixadas;
  4. se nada disso existir, uma passagem do Evangelho embutida no próprio código.

O valor devolvido é um TextoEvangelho: um texto comum para a linguagem
(pode ser pregado, concatenado, medido com tamanho()), mas que carrega
também a leitura estruturada para a IDE exibir de forma formatada.
"""

import datetime as dt
import json
import os
import random
import re
import textwrap
import urllib.error
import urllib.request

URL_API = "https://liturgia.up.railway.app/v2/"
# Espera (segundos) de cada tentativa: a primeira é curta porque algumas redes
# descartam a primeira conexão; as seguintes dão tempo ao servidor gratuito "acordar".
ESPERAS = (1.5, 4, 6)
ARQUIVO_CACHE = os.path.join(os.path.expanduser("~"), ".evangelho", "cache_liturgia.json")

_cache_memoria = {}

# Passagens usadas quando não há rede nem cache (tradução Almeida, domínio público).
EMBUTIDOS = [
    {
        "referencia": "Jo 1,1-5",
        "titulo": "Evangelho de Jesus Cristo segundo João",
        "versiculos": [
            (1, "No princípio era o Verbo, e o Verbo estava com Deus, e o Verbo era Deus."),
            (2, "Ele estava no princípio com Deus."),
            (3, "Todas as coisas foram feitas por ele, e sem ele nada do que foi feito se fez."),
            (4, "Nele estava a vida, e a vida era a luz dos homens."),
            (5, "E a luz resplandece nas trevas, e as trevas não a compreenderam."),
        ],
    },
    {
        "referencia": "Mt 5,3-10",
        "titulo": "Evangelho de Jesus Cristo segundo Mateus",
        "versiculos": [
            (3, "Bem-aventurados os pobres de espírito, porque deles é o Reino dos céus."),
            (4, "Bem-aventurados os que choram, porque eles serão consolados."),
            (5, "Bem-aventurados os mansos, porque eles herdarão a terra."),
            (6, "Bem-aventurados os que têm fome e sede de justiça, porque eles serão fartos."),
            (7, "Bem-aventurados os misericordiosos, porque eles alcançarão misericórdia."),
            (8, "Bem-aventurados os limpos de coração, porque eles verão a Deus."),
            (9, "Bem-aventurados os pacificadores, porque eles serão chamados filhos de Deus."),
            (10, "Bem-aventurados os que sofrem perseguição por causa da justiça, "
                 "porque deles é o Reino dos céus."),
        ],
    },
]


class ErroLiturgia(Exception):
    pass


class TextoEvangelho(str):
    """Texto que também guarda a leitura estruturada (usado pela IDE)."""

    def __new__(cls, leitura):
        obj = super().__new__(cls, formatar_texto(leitura))
        obj.leitura = leitura
        return obj


# ------------------------------------------------------------ versículos
# Na API os números dos versículos vêm colados ao texto: "...cego. 2Os discípulos..."
# Um número é marcador de versículo quando vem no início ou após espaço/[/(/aspas
# e é seguido imediatamente por uma letra ou por aspas.
_MARCADOR = re.compile(r"(?<![^\s\[(“\"‘«])(\d{1,3})(?=[^\W\d_]|[“\"‘«\[(])")


def separar_versiculos(texto):
    """Divide o texto da API em [(número, texto), ...]."""
    texto = re.sub(r"\s+", " ", texto).strip()
    partes = _MARCADOR.split(texto)
    # partes = [prefixo, num1, txt1, num2, txt2, ...]
    prefixo, resto = partes[0], partes[1:]
    versiculos = []
    for i in range(0, len(resto), 2):
        num, trecho = int(resto[i]), resto[i + 1]
        if versiculos and num <= versiculos[-1][0]:
            # número fora de ordem: não é marcador, devolve ao texto
            versiculos[-1] = (versiculos[-1][0], f"{versiculos[-1][1]}{num}{trecho}")
            continue
        versiculos.append((num, trecho.strip()))
    if not versiculos:
        return [(None, prefixo)] if prefixo else []
    if prefixo.strip():
        n, t = versiculos[0]
        versiculos[0] = (n, f"{prefixo.strip()} {t}")
    return versiculos


# ------------------------------------------------------------ formatação
def formatar_texto(leitura, largura=78):
    """Versão em texto puro (terminal, REPL e concatenação na linguagem)."""
    linhas = []
    cab = f"✝ EVANGELHO DO DIA — {leitura['data']}"
    linhas += [cab, "═" * len(cab)]
    if leitura.get("liturgia"):
        cor = f"  ·  cor litúrgica: {leitura['cor']}" if leitura.get("cor") else ""
        linhas.append(f"{leitura['liturgia']}{cor}")
    linhas.append(f"{leitura['referencia']} — {leitura['titulo']}")
    linhas.append("")
    for num, texto in leitura["versiculos"]:
        rotulo = f"{num:>3}  " if num is not None else "     "
        linhas.append(textwrap.fill(texto, largura, initial_indent=rotulo,
                                    subsequent_indent=" " * len(rotulo)))
    linhas += ["", "Palavra da Salvação. — Glória a vós, Senhor!"]
    if leitura.get("aviso"):
        linhas.append(f"({leitura['aviso']})")
    return "\n".join(linhas)


# ------------------------------------------------------------ rede/cache
def _buscar_json(data):
    """Faz a requisição HTTP. Separado para poder ser substituído nos testes."""
    url = f"{URL_API}?dia={data.day:02d}&mes={data.month:02d}&ano={data.year}"
    req = urllib.request.Request(url, headers={"User-Agent": "Evangelho-Linguagem/1.0"})
    # Algumas redes (firewall/antivírus) descartam a primeira conexão ou o servidor
    # gratuito demora a "acordar": tentamos algumas vezes com espera curta.
    for tentativa, espera in enumerate(ESPERAS):
        try:
            with urllib.request.urlopen(req, timeout=espera) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError:
            raise  # o servidor respondeu: repetir não muda nada
        except (urllib.error.URLError, TimeoutError, OSError):
            if tentativa == len(ESPERAS) - 1:
                raise


def _ler_cache_disco():
    try:
        with open(ARQUIVO_CACHE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _salvar_cache_disco(chave, leitura):
    try:
        cache = _ler_cache_disco()
        cache[chave] = leitura
        # guarda só as 60 datas mais recentes
        for velha in sorted(cache)[:-60]:
            del cache[velha]
        os.makedirs(os.path.dirname(ARQUIVO_CACHE), exist_ok=True)
        with open(ARQUIVO_CACHE, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False)
    except OSError:
        pass  # cache é só uma conveniência


def _converter(dados, data):
    if "erro" in dados:
        raise ErroLiturgia(dados["erro"])
    evangelhos = (dados.get("leituras") or {}).get("evangelho") or []
    if not evangelhos:
        raise ErroLiturgia("a liturgia desta data não tem Evangelho")
    ev = evangelhos[0]
    return {
        "data": dados.get("data") or data.strftime("%d/%m/%Y"),
        "liturgia": dados.get("liturgia", ""),
        "cor": dados.get("cor", ""),
        "referencia": ev.get("referencia", ""),
        "titulo": ev.get("titulo", "Evangelho"),
        "versiculos": separar_versiculos(ev.get("texto", "")),
        "origem": "online",
    }


def obter_evangelho(data=None):
    """Devolve um TextoEvangelho para a data (hoje, se None). Nunca falha por falta de rede."""
    data = data or dt.date.today()
    chave = data.isoformat()

    if chave in _cache_memoria:
        return TextoEvangelho(_cache_memoria[chave])

    motivo = None
    if os.environ.get("EVANGELHO_OFFLINE") != "1":
        try:
            leitura = _converter(_buscar_json(data), data)
            _cache_memoria[chave] = leitura
            _salvar_cache_disco(chave, leitura)
            return TextoEvangelho(leitura)
        except urllib.error.HTTPError as e:
            motivo = "não há liturgia para esta data" if e.code == 404 else f"o servidor respondeu {e.code}"
        except (urllib.error.URLError, TimeoutError, OSError):
            motivo = "sem conexão com a internet"
        except (ValueError, KeyError, ErroLiturgia) as e:
            motivo = f"resposta inesperada da API: {e}"
    else:
        motivo = "modo offline"

    # 1ª salvaguarda: cache em disco da mesma data
    cache = _ler_cache_disco()
    if chave in cache:
        leitura = dict(cache[chave], origem="cache", aviso=f"{motivo}; leitura salva anteriormente")
        _cache_memoria[chave] = leitura
        return TextoEvangelho(leitura)

    # 2ª salvaguarda: passagem embutida
    base = random.choice(EMBUTIDOS)
    leitura = {
        "data": data.strftime("%d/%m/%Y"),
        "liturgia": "",
        "cor": "",
        "referencia": base["referencia"],
        "titulo": base["titulo"],
        "versiculos": list(base["versiculos"]),
        "origem": "offline",
        "aviso": f"{motivo}; exibindo uma passagem guardada no próprio interpretador",
    }
    return TextoEvangelho(leitura)
