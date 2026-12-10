import os
import unittest
from datetime import datetime
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from pymongo import MongoClient

from app.database import criar_indices, get_db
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
        cls.db.despesas.insert_many([
            {"_id": "desp_1", "id_deputado": "1", "ano": 2026, "mes": 1, "tipoDespesa": "DIVULGAÇÃO",
             "nomeFornecedor": "Fornecedor Um", "cnpjCpfFornecedor": "001", "valorDocumento": 120.0,
             "valorLiquido": 100.0, "dataDocumento": datetime(2026, 1, 31, 23, 59, 59, 999000)},
            {"_id": "desp_2", "id_deputado": "1", "ano": 2026, "mes": 2, "tipoDespesa": "PASSAGENS",
             "nomeFornecedor": "Fornecedor Dois", "cnpjCpfFornecedor": "002", "valorDocumento": 300.0,
             "valorLiquido": 300.0, "dataDocumento": datetime(2026, 2, 1)},
            {"_id": "desp_3", "id_deputado": "2", "ano": 2026, "mes": 1, "tipoDespesa": "DIVULGAÇÃO",
             "nomeFornecedor": "Fornecedor Um", "cnpjCpfFornecedor": "001", "valorDocumento": 200.0,
             "valorLiquido": 200.0, "dataDocumento": datetime(2026, 1, 15)},
        ])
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

    def test_despesas_com_intervalo_inclusivo_e_filtros_combinados(self):
        params = {
            "data_inicio": "2026-01-01", "data_fim": "2026-01-31", "valor_min": 100, "valor_max": 200,
            "fornecedor": "um", "cnpj_cpf": "001", "tipo": "divulg", "ano": 2026, "mes": 1,
            "ordenar_por": "valorLiquido", "ordem": "desc",
        }
        resposta = self.client.get("/despesas", params=params)
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["total"], 2)
        self.assertEqual([d["_id"] for d in resposta.json()["itens"]], ["desp_3", "desp_1"])
        notas = self.client.get("/deputados/1/despesas", params={
            "data_inicio": "2026-01-31", "data_fim": "2026-01-31", "ano": 2026, "mes": 1,
            "tipo": "divulg", "valor_min": 100, "valor_max": 100,
        })
        self.assertEqual(notas.status_code, 200)
        self.assertEqual([d["_id"] for d in notas.json()["itens"]], ["desp_1"])

    def test_despesas_paginacao_e_deputado_sem_notas(self):
        resposta = self.client.get("/despesas?tamanho=1&pagina=2&ordenar_por=valorLiquido&ordem=desc")
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta.json()["itens"][0]["valorLiquido"], 200)
        self.assertEqual(resposta.json()["total_paginas"], 3)
        self.assertEqual(self.client.get("/deputados/3/despesas").json()["total"], 0)
        self.assertEqual(self.client.get("/deputados/999/despesas").status_code, 404)

    def test_despesas_rejeitam_faixas_invalidas(self):
        for caminho in ["/despesas", "/deputados/1/despesas"]:
            for params in [
                {"data_inicio": "2026-02-01", "data_fim": "2026-01-01"},
                {"data_inicio": "2026-02-31"}, {"valor_min": 200, "valor_max": 100},
                {"mes": 13}, {"valor_min": "nan"}, {"valor_max": "inf"},
            ]:
                with self.subTest(caminho=caminho, params=params):
                    resposta = self.client.get(caminho, params=params)
                    self.assertEqual(resposta.status_code, 422)
                    self.assertEqual(resposta.json()["status"], 422)

    def test_indice_de_data_substitui_o_indice_com_erro(self):
        self.db.despesas.create_index("dataDocumeto")
        criar_indices(self.db)
        indices = self.db.despesas.index_information()
        self.assertNotIn("dataDocumeto_1", indices)
        notas = list(self.db.despesas.find({
            "dataDocumento": {"$gte": datetime(2026, 1, 1), "$lt": datetime(2026, 2, 1)},
        }).hint("dataDocumento_1"))
        self.assertEqual({d["_id"] for d in notas}, {"desp_1", "desp_3"})

    def test_recursos_inexistentes(self):
        for caminho in ["/frentes/999", "/deputados/999", "/deputados/999/ocupacoes",
                        "/deputados/999/frentes", "/deputados/3/gabinete", "/rota-inexistente"]:
            with self.subTest(caminho=caminho):
                resposta = self.client.get(caminho)
                self.assertEqual(resposta.status_code, 404)
                self.assertEqual(resposta.json()["status"], 404)

    def test_estatisticas_de_gastos_preservam_totais(self):
        ranking = self.client.get("/estatisticas/ranking-despesas?limite=1").json()
        self.assertEqual((ranking[0]["id_deputado"], ranking[0]["total_gasto"], ranking[0]["ticket_medio"]),
                         ("1", 400.0, 200.0))
        partidos = self.client.get("/estatisticas/despesas-por-partido").json()
        self.assertEqual(sum(p["total_gasto"] for p in partidos), 600.0)
        abc = next(p for p in partidos if p["partido"] == "ABC")
        self.assertEqual((abc["quantidade_notas"], abc["deputados_com_despesa"], abc["media_por_deputado"]),
                         (2, 1, 400.0))
        meses = self.client.get("/estatisticas/despesas-por-mes").json()
        self.assertEqual([m["mes"] for m in meses], [1, 2])
        self.assertEqual(sum(m["valor_liquido"] for m in meses), 600.0)
        self.assertEqual(sum(m["valor_bruto"] for m in meses), 620.0)
        fornecedores = self.client.get("/estatisticas/top-fornecedores").json()
        primeiro = next(f for f in fornecedores if f["cnpj_cpf"] == "001")
        self.assertEqual((primeiro["total_recebido"], primeiro["deputados_atendidos"]), (300.0, 2))

    def test_estatisticas_de_cadastro_e_relacionamentos(self):
        nascimento = self.client.get("/estatisticas/deputados-por-uf").json()
        representacao = self.client.get("/estatisticas/deputados-por-uf?base=representacao").json()
        self.assertEqual(sum(u["total_deputados"] for u in nascimento), 3)
        self.assertEqual(sum(u["total_deputados"] for u in representacao), 2)
        redes = self.client.get("/estatisticas/redes-sociais").json()
        self.assertEqual({r["plataforma"]: r["total_perfis"] for r in redes},
                         {"Instagram": 2, "Facebook": 1, "Twitter/X": 1})
        bancadas = self.client.get("/estatisticas/bancadas-por-genero").json()
        self.assertEqual(sum(b["total_deputados"] for b in bancadas), 2)
        frentes = self.client.get("/estatisticas/frentes-mais-numerosas?limite=1").json()
        self.assertEqual((frentes[0]["id_frente"], frentes[0]["total_membros"]), ("10", 2))

    def test_estatisticas_preservam_gastos_sem_gabinete(self):
        self.db.despesas.insert_one({
            "_id": "desp_sem_gabinete", "id_deputado": "3", "ano": 2026, "mes": 2,
            "tipoDespesa": "OUTRAS", "valorDocumento": 50.0, "valorLiquido": 50.0,
            "cnpjCpfFornecedor": None,
        })
        try:
            partidos = self.client.get("/estatisticas/despesas-por-partido").json()
            self.assertEqual(sum(p["total_gasto"] for p in partidos), 650.0)
            sem_partido = next(p for p in partidos if p["partido"] == "NÃO INFORMADO")
            self.assertEqual(sem_partido["total_gasto"], 50.0)
            ranking = self.client.get("/estatisticas/ranking-despesas").json()
            carla = next(d for d in ranking if d["id_deputado"] == "3")
            self.assertIsNone(carla["partido"])
            fornecedores = self.client.get("/estatisticas/top-fornecedores").json()
            self.assertEqual({f["cnpj_cpf"] for f in fornecedores}, {"001", "002"})
        finally:
            self.db.despesas.delete_one({"_id": "desp_sem_gabinete"})

    def test_estatisticas_sem_dados_e_parametros_invalidos(self):
        for nome in ["ranking-despesas", "despesas-por-partido", "top-fornecedores", "despesas-por-mes"]:
            resposta = self.client.get(f"/estatisticas/{nome}?ano=2025")
            self.assertEqual(resposta.status_code, 200)
            self.assertEqual(resposta.json(), [])
        for caminho in ["/estatisticas/ranking-despesas?limite=0", "/estatisticas/top-fornecedores?limite=101",
                        "/estatisticas/deputados-por-uf?base=invalida", "/estatisticas/despesas-por-mes?ano=abc"]:
            with self.subTest(caminho=caminho):
                self.assertEqual(self.client.get(caminho).status_code, 422)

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
