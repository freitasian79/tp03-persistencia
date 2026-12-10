import os
import unittest
from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.database import get_db
from app.main import app


@unittest.skipUnless(os.getenv("TP03_TEST_MONGODB_URI"), "Defina TP03_TEST_MONGODB_URI para testar com MongoDB")
class ApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mongo = MongoClient(os.environ["TP03_TEST_MONGODB_URI"], serverSelectionTimeoutMS=4000)
        cls.db = cls.mongo[f"tp03_teste_{uuid4().hex}"]
        cls.addClassCleanup(cls.mongo.close)
        cls.addClassCleanup(cls.mongo.drop_database, cls.db.name)
        cls.db.deputados.insert_many([
            {"_id": "camara_1", "id_deputado": "1", "uri": "https://exemplo/deputados/1",
             "nome": "Ana", "nomeCivil": "Ana Maria", "siglaSexo": "F", "ufNascimento": "CE",
             "dataNascimento": datetime(1980, 1, 31), "idLegislaturaInicial": 56,
             "idLegislaturaFinal": 57, "urlRedeSocial": ["https://facebook.com/ana", "https://instagram.com/ana"]},
            {"_id": "camara_2", "id_deputado": "2", "uri": "https://exemplo/deputados/2",
             "nome": "Bruno", "siglaSexo": "M", "ufNascimento": "SP", "dataNascimento": datetime(1990, 5, 1),
             "idLegislaturaInicial": 57, "idLegislaturaFinal": 57,
             "urlRedeSocial": ["https://instagram.com/bruno", "https://x.com/bruno"]},
            {"_id": "camara_3", "id_deputado": "3", "uri": "https://exemplo/deputados/3",
             "nome": "Carla", "siglaSexo": "F", "ufNascimento": "CE", "urlRedeSocial": []},
        ])
        cls.db.gabinetes.insert_many([
            {"_id": "gab_1", "id_deputado": "1", "nome": "Ana", "siglaPartido": "ABC", "siglaUf": "CE",
             "predio": "4", "andar": "1", "situacao": "Exercício"},
            {"_id": "gab_2", "id_deputado": "2", "nome": "Bruno", "siglaPartido": "PCdoB", "siglaUf": "SP",
             "predio": "4", "andar": "2", "situacao": "Suplência"},
        ])
        cls.db.ocupacoes.insert_many([
            {"_id": "ocup_1", "id_deputado": "1", "titulo": "Professora", "entidade": "Universidade",
             "entidadeUF": "CE", "anoInicio": 2000},
            {"_id": "ocup_2", "id_deputado": "1", "titulo": "Diretora", "entidade": "Escola", "anoInicio": 2010},
        ])
        cls.db.frentes.insert_one({
            "_id": "frente_10", "id_frente": "10", "titulo": "Educação", "idLegislatura": 57,
            "deputados_ids": ["1", "2"], "coordenador": {"id_deputado": "1", "nome": "Ana"},
        })
        app.dependency_overrides[get_db] = lambda: cls.db
        cls.addClassCleanup(app.dependency_overrides.clear)
        cls.client = TestClient(app)
        cls.addClassCleanup(cls.client.close)

    def test_filtra_deputados_por_partido_nome_civil_e_datas(self):
        resposta = self.client.get("/deputados", params={
            "partido": "abc", "nome": "maria", "uf": "ce", "sexo": "f", "legislatura": 57,
            "nascimento_de": "1980-01-31", "nascimento_ate": "1980-01-31",
        })
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual([d["id_deputado"] for d in resposta.json()["itens"]], ["1"])

    def test_paginacao_e_ordenacao(self):
        resposta = self.client.get("/deputados?pagina=2&tamanho=1&ordenar_por=nome&ordem=desc")
        pagina = resposta.json()
        self.assertEqual((pagina["total"], pagina["total_paginas"], pagina["pagina"]), (3, 3, 2))
        self.assertEqual(pagina["itens"][0]["nome"], "Bruno")

    def test_partido_com_caixa_mista(self):
        for caminho in ["/deputados?partido=pcdob", "/gabinetes?partido=PCDOB"]:
            with self.subTest(caminho=caminho):
                resposta = self.client.get(caminho)
                self.assertEqual(resposta.status_code, 200)
                self.assertEqual([d["id_deputado"] for d in resposta.json()["itens"]], ["2"])

    def test_ocupacoes_comecam_pelas_mais_recentes(self):
        for caminho in ["/ocupacoes", "/deputados/1/ocupacoes"]:
            with self.subTest(caminho=caminho):
                padrao = self.client.get(caminho).json()["itens"]
                crescente = self.client.get(caminho, params={"ordem": "asc"}).json()["itens"]
                self.assertEqual([d["anoInicio"] for d in padrao], [2010, 2000])
                self.assertEqual([d["anoInicio"] for d in crescente], [2000, 2010])

    def test_consultas_de_colecoes_relacionadas(self):
        for caminho, total in [
            ("/gabinetes?uf=ce&partido=abc&predio=4&andar=1&situacao_diferente_de=Suplência", 1),
            ("/ocupacoes?cargo=prof&entidade=univers&uf=ce", 1),
            ("/frentes?titulo=educ&legislatura=57", 1),
            ("/deputados/1/ocupacoes?ordenar_por=anoInicio&ordem=desc", 2),
            ("/deputados/1/frentes", 1),
            ("/deputados/3/ocupacoes", 0),
        ]:
            with self.subTest(caminho=caminho):
                resposta = self.client.get(caminho)
                self.assertEqual(resposta.status_code, 200)
                self.assertEqual(resposta.json()["total"], total)
        self.assertEqual(self.client.get("/deputados/1/gabinete").json()["siglaPartido"], "ABC")

    def test_lookup_de_perfil_e_membros(self):
        perfil = self.client.get("/deputados/1").json()
        self.assertEqual(perfil["gabinete"]["_id"], "gab_1")
        self.assertEqual(len(perfil["ocupacoes"]), 2)
        self.assertEqual(perfil["frentes"][0]["coordenador"]["nome"], "Ana")
        frente = self.client.get("/frentes/10").json()
        self.assertEqual({m["id_deputado"] for m in frente["membros"]}, {"1", "2"})

    def test_ids_e_parametros_invalidos(self):
        for caminho in [
            "/deputados/abc", "/frentes/abc", "/deputados?pagina=0", "/deputados?tamanho=101",
            "/deputados?ordem=invalida", "/deputados?nascimento_de=1980-02-31",
            "/deputados?nascimento_de=2000-01-01&nascimento_ate=1980-01-01",
            "/deputados/comparar?ids=1&ids=1",
        ]:
            with self.subTest(caminho=caminho):
                resposta = self.client.get(caminho)
                self.assertEqual(resposta.status_code, 422)
                self.assertEqual(resposta.json()["status"], 422)

    def test_recursos_inexistentes(self):
        for caminho in ["/frentes/999", "/deputados/999", "/deputados/999/ocupacoes",
                        "/deputados/999/frentes", "/deputados/3/gabinete", "/rota-inexistente"]:
            with self.subTest(caminho=caminho):
                resposta = self.client.get(caminho)
                self.assertEqual(resposta.status_code, 404)
                self.assertEqual(resposta.json()["status"], 404)

    def test_sistema_e_indisponibilidade_do_banco(self):
        for caminho in ["/", "/docs", "/openapi.json"]:
            self.assertEqual(self.client.get(caminho).status_code, 200)
        indisponivel = MongoClient("mongodb://127.0.0.1:1", serverSelectionTimeoutMS=50)
        try:
            with patch("app.main.get_client", return_value=indisponivel):
                resposta = self.client.get("/health")
            self.assertEqual(resposta.status_code, 503)
            self.assertEqual(resposta.json()["status"], 503)
        finally:
            indisponivel.close()


if __name__ == "__main__":
    unittest.main()
