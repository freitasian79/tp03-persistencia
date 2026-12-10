import csv
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from pymongo import MongoClient

from scripts.camara_transformacao import transformar_ocupacao
from scripts.importar_dados import importar_colecao


class TransformacaoTest(unittest.TestCase):
    def test_ocupacoes_em_locais_diferentes_tem_chaves_diferentes(self):
        linha = {
            "id": "1", "uri": "https://exemplo/deputados/1", "titulo": "Professor",
            "entidade": "Universidade", "entidadeUF": "CE", "entidadePais": "Brasil",
            "anoInicio": "2000", "anoFim": "2005",
        }
        original = transformar_ocupacao(linha)
        outra_uf = transformar_ocupacao({**linha, "entidadeUF": "SP"})
        outro_pais = transformar_ocupacao({**linha, "entidadePais": "Portugal"})
        self.assertEqual(len({original["_id"], outra_uf["_id"], outro_pais["_id"]}), 3)
        self.assertEqual(original["uri"], linha["uri"])


@unittest.skipUnless(os.getenv("TP03_TEST_MONGODB_URI"), "Defina TP03_TEST_MONGODB_URI para testar com MongoDB")
class ImportacaoTest(unittest.TestCase):
    def setUp(self):
        self.client = MongoClient(os.environ["TP03_TEST_MONGODB_URI"], serverSelectionTimeoutMS=4000)
        self.db = self.client[f"tp03_teste_{uuid4().hex}"]
        self.pasta = TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.addCleanup(self.client.close)
        self.addCleanup(self.client.drop_database, self.db.name)
        self.db.deputados.insert_one({"_id": "camara_1", "id_deputado": "1"})

    def escrever_csv(self, nome, linhas):
        caminho = Path(self.pasta.name) / nome
        with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
            escritor = csv.DictWriter(arquivo, fieldnames=list(linhas[0]), delimiter=";")
            escritor.writeheader()
            escritor.writerows(linhas)
        return caminho

    def test_descarta_orfaos_e_duplicatas_sem_perder_locais(self):
        linha = {
            "id": "1", "uri": "https://exemplo/deputados/1", "titulo": "Professor",
            "entidade": "Universidade", "entidadeUF": "CE", "entidadePais": "Brasil",
            "anoInicio": "2000", "anoFim": "2005",
        }
        caminho = self.escrever_csv("deputadosOcupacoes.csv", [
            linha, linha, {**linha, "entidadeUF": "SP"}, {**linha, "id": "999"},
        ])
        resultado = importar_colecao(self.db, "ocupacoes", caminho, tamanho_lote=1)
        self.assertEqual(resultado["registros_processados"], 2)
        self.assertEqual(resultado["duplicatas_descartadas"], 1)
        self.assertEqual(resultado["referencias_orfas"], 1)
        importar_colecao(self.db, "ocupacoes", caminho)
        self.assertEqual(self.db.ocupacoes.count_documents({}), 2)

    def test_mescla_detalhes_e_remove_membros_inexistentes(self):
        linha = {"id": "10", "uri": "https://exemplo/frentes/10", "titulo": "Educação",
                 "deputado_.id": "1", "deputado_.idLegislatura": "57"}
        caminho = self.escrever_csv("frentesDeputados.csv", [
            linha, linha, {**linha, "deputado_.id": "999"},
        ])
        self.escrever_csv("frentesDetalhes.csv", [{
            "id_frente": "10", "situacao": "Ativa", "telefone": "1234", "email": "contato@exemplo.com",
            "urlDocumento": "https://exemplo/documento", "coordenador_id": "1",
            "coordenador_nome": "Ana", "coordenador_partido": "ABC", "coordenador_uf": "CE",
        }])
        resultado = importar_colecao(self.db, "frentes", caminho)
        self.assertEqual(resultado["referencias_orfas"], 1)
        self.assertEqual(resultado["duplicatas_descartadas"], 1)
        doc = self.db.frentes.find_one({"id_frente": "10"})
        self.assertEqual(doc["deputados_ids"], ["1"])
        self.assertEqual(doc["coordenador"]["id_deputado"], "1")
        self.assertEqual(doc["urlDocumento"], "https://exemplo/documento")
        importar_colecao(self.db, "frentes", caminho)
        self.assertEqual(self.db.frentes.count_documents({}), 1)

    def test_exige_cadastro_de_deputados(self):
        self.db.deputados.delete_many({})
        with self.assertRaisesRegex(ValueError, "Importe a coleção deputados"):
            importar_colecao(self.db, "ocupacoes", Path("inexistente.csv"))


if __name__ == "__main__":
    unittest.main()
