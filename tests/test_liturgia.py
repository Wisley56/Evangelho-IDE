"""Testes de evangelho_do_dia() — a rede é sempre simulada, então rodam offline."""

import datetime as dt
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from evangelho import compilar, liturgia
from evangelho.interpreter import Interpretador

RESPOSTA = {
    "data": "15/03/2026",
    "liturgia": "4º Domingo da Quaresma",
    "cor": "Roxo",
    "leituras": {
        "evangelho": [{
            "referencia": "Jo 9,1-3",
            "titulo": "Proclamação do Evangelho de Jesus Cristo segundo João",
            "texto": "[Naquele tempo, 1ao passar, Jesus viu um cego de nascença.] "
                     "2Os discípulos perguntaram: “Quem pecou?” 3Jesus respondeu: “Nem ele.”",
        }]
    },
}


class TestLiturgia(unittest.TestCase):
    def setUp(self):
        liturgia._cache_memoria.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.cache = mock.patch.object(liturgia, "ARQUIVO_CACHE",
                                       os.path.join(self.tmp.name, "cache.json"))
        self.cache.start()
        os.environ.pop("EVANGELHO_OFFLINE", None)

    def tearDown(self):
        self.cache.stop()
        self.tmp.cleanup()

    def test_separar_versiculos(self):
        v = liturgia.separar_versiculos(RESPOSTA["leituras"]["evangelho"][0]["texto"])
        self.assertEqual([n for n, _ in v], [1, 2, 3])
        self.assertTrue(v[0][1].startswith("[Naquele tempo, ao passar"))
        self.assertTrue(v[1][1].startswith("Os discípulos"))

    def test_numero_com_espaco_nao_e_versiculo(self):
        v = liturgia.separar_versiculos("1Havia 38 anos que estava doente. 2Jesus o viu.")
        self.assertEqual([n for n, _ in v], [1, 2])
        self.assertIn("38 anos", v[0][1])

    def test_online(self):
        with mock.patch.object(liturgia, "_buscar_json", return_value=RESPOSTA):
            t = liturgia.obter_evangelho(dt.date(2026, 3, 15))
        self.assertEqual(t.leitura["origem"], "online")
        self.assertEqual(t.leitura["referencia"], "Jo 9,1-3")
        self.assertIn("Quem pecou?", t)

    def test_sem_rede_usa_cache_em_disco(self):
        data = dt.date(2026, 3, 15)
        with mock.patch.object(liturgia, "_buscar_json", return_value=RESPOSTA):
            liturgia.obter_evangelho(data)
        liturgia._cache_memoria.clear()
        erro = urllib.error.URLError("sem rede")
        with mock.patch.object(liturgia, "_buscar_json", side_effect=erro):
            t = liturgia.obter_evangelho(data)
        self.assertEqual(t.leitura["origem"], "cache")
        self.assertIn("sem conexão", t.leitura["aviso"])

    def test_sem_rede_e_sem_cache_usa_passagem_embutida(self):
        with mock.patch.object(liturgia, "_buscar_json", side_effect=TimeoutError()):
            t = liturgia.obter_evangelho(dt.date(2026, 3, 15))
        self.assertEqual(t.leitura["origem"], "offline")
        self.assertIn("Bem-aventurados" if "Mt" in t.leitura["referencia"] else "Verbo", t)

    def test_funcao_nativa_na_linguagem(self):
        c = compilar("genesis batizar leitura = evangelho_do_dia(15, 3, 2026); pregar tamanho(leitura) > 0; apocalipse")
        self.assertTrue(c.ok)
        saida = []
        with mock.patch.object(liturgia, "_buscar_json", return_value=RESPOSTA):
            Interpretador(saida=saida.append).executar(c.arvore)
        self.assertEqual(saida, ["luz"])

    def test_aridade_e_data_invalida(self):
        self.assertFalse(compilar("genesis pregar evangelho_do_dia(1, 2, 3, 4); apocalipse").ok)
        c = compilar("genesis pregar evangelho_do_dia(31, 2); apocalipse")
        from evangelho import ErroExecucao
        with self.assertRaises(ErroExecucao):
            Interpretador(saida=lambda s: None).executar(c.arvore)


if __name__ == "__main__":
    unittest.main()
