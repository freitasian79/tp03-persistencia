import os
import unittest
from datetime import date, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pymongo import MongoClient

from scripts.demo_crud import executar_demo
from scripts.explain_indices import comparar_indices
from scripts.gerar_relatorio import gerar_relatorio


@unittest.skipUnless(os.getenv("TP03_TEST_MONGODB_URI"), "Defina TP03_TEST_MONGODB_URI para testar com MongoDB")
class DemonstracoesTest(unittest.TestCase):
    def setUp(self):
        self.client = MongoClient(os.environ["TP03_TEST_MONGODB_URI"], serverSelectionTimeoutMS=4000)
        self.db = self.client[f"tp03_teste_{uuid4().hex}"]
        self.addCleanup(self.client.close)
        self.addCleanup(self.client.drop_database, self.db.name)
        self.db.deputados.insert_one({"_id": "camara_1", "id_deputado": "1", "nome": "Ana", "siglaSexo": "F"})
        self.db.gabinetes.insert_one({"_id": "gab_1", "id_deputado": "1", "siglaPartido": "ABC"})
        self.db.despesas.insert_many([
            {"_id": "desp_1", "id_deputado": "1", "ano": 2026, "mes": 1, "valorDocumento": 100.0,
             "valorLiquido": 100.0, "dataDocumento": datetime(2026, 1, 31),
             "cnpjCpfFornecedor": "001", "nomeFornecedor": "<script>alert(1)</script>"},
            {"_id": "desp_2", "id_deputado": "1", "ano": 2026, "mes": 2, "valorDocumento": 200.0,
             "valorLiquido": 200.0, "dataDocumento": datetime(2026, 2, 1),
             "cnpjCpfFornecedor": "002", "nomeFornecedor": "Outro fornecedor"},
        ])

    def test_demo_crud_preserva_colecoes_originais(self):
        colecoes = set(self.db.list_collection_names())
        resultado = executar_demo(self.db)
        self.assertEqual((resultado["update_one"], resultado["update_many"],
                          resultado["delete_one"], resultado["delete_many"]), (1, 2, 1, 2))
        self.assertEqual(resultado["registros_restantes"], 0)
        self.assertEqual(resultado["find"][0]["_id"], "demo_2")
        self.assertEqual(set(self.db.list_collection_names()), colecoes)
        self.assertEqual(self.db.despesas.count_documents({}), 2)

    def test_explain_preserva_indices_e_dados_originais(self):
        self.db.despesas.create_index("dataDocumento")
        indices = self.db.despesas.index_information()
        colecoes = set(self.db.list_collection_names())
        resultado = comparar_indices(self.db, date(2026, 1, 1), date(2026, 1, 31))
        self.assertEqual(resultado["sem_indice"]["documentos_retornados"], 1)
        self.assertEqual(resultado["com_indice"]["documentos_retornados"], 1)
        self.assertEqual(self.db.despesas.index_information(), indices)
        self.assertEqual(set(self.db.list_collection_names()), colecoes)
        self.assertEqual(self.db.despesas.count_documents({}), 2)

    def test_relatorio_gera_graficos_e_escapa_textos(self):
        self.db.despesas.update_one({"_id": "desp_1"}, {"$set": {"valorLiquido": 400.0}})
        with TemporaryDirectory() as pasta:
            saida = Path(pasta)
            dados = gerar_relatorio(self.db, saida)
            self.assertEqual(dados["total_gasto"], 600.0)
            for nome in ["despesas_por_mes.png", "despesas_por_partido.png", "top_fornecedores.png",
                         "bancadas_por_genero.png"]:
                self.assertTrue((saida / nome).read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))
            html = (saida / "relatorio.html").read_text()
            self.assertIn("&lt;script&gt;", html)
            self.assertNotIn("<script>", html)

    def test_relatorio_sem_despesas(self):
        self.db.despesas.delete_many({})
        with TemporaryDirectory() as pasta:
            dados = gerar_relatorio(self.db, Path(pasta))
            self.assertEqual(dados["total_gasto"], 0)
            self.assertIn("Sem dados de despesas", (Path(pasta) / "relatorio.html").read_text())


if __name__ == "__main__":
    unittest.main()
