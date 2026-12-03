# API Câmara dos Deputados — MongoDB + FastAPI (TP3)

API REST **somente leitura (`GET`)** desenvolvida para o Trabalho Prático 3 da disciplina **QXD0099 (Persistência de Dados — UFC Quixadá)**, utilizando **MongoDB** e **FastAPI** sobre os dados abertos da Câmara dos Deputados.

---

## Status Atual do Projeto (Para Colaboradores)

A base de dados, o pipeline de ETL e os schemas Pydantic já estão prontos. Falta implementar a camada de consultas, as rotas FastAPI e a aplicação principal.

### Concluído
- [x] **Estrutura e Configuração:** Ambiente virtual (`venv`), `.env.example`, `requirements.txt` e `app/config.py`.
- [x] **Conexão e Índices:** `app/database.py` configurado com PyMongo e criação automática de índices (`criar_indices`).
- [x] **Dados Brutos (`dados/`):** CSVs extraídos (`deputados.csv`, `gabinetes.csv`, `deputadosOcupacoes.csv`, `Ano-2026.csv` e `frentesDeputados.csv`).
- [x] **ETL e Carga no MongoDB (`scripts/`):**
  - `gerar_gabinetes_csv.py`: coleta dados atuais de gabinetes via API oficial da Câmara.
  - `camara_transformacao.py`: limpeza, tipagem e modelagem dos documentos das 5 coleções.
  - `importar_dados.py`: carga em lotes idempotente (`ReplaceOne` + `upsert=True`) no banco `camara_deputados`.
- [x] **Modelos de Saída:** `app/schemas.py` implementado com validação Pydantic.

### Pendente (Próximos Passos)
- [ ] **Camada de Consultas (`app/consultas.py`):** implementar filtros paginados, junções (`$lookup`) e pipelines do Aggregation Framework.
- [ ] **Routers FastAPI (`app/routers/`):** criar rotas `GET` para cada coleção (`deputados.py`, `gabinetes.py`, `ocupacoes.py`, `despesas.py`, `frentes.py`) e para indicadores (`estatisticas.py`).
- [ ] **Aplicação Principal (`app/main.py`):** conectar os routers, definir `/`, `/health` e subir o servidor via Uvicorn.

---

## Estrutura Atual do Repositório

```text
tp03 - persistencia/
├── app/
│   ├── config.py                  # Carrega variáveis do .env (MONGO_URI, MONGO_DB)
│   ├── database.py                # Conexão com MongoDB e criação de índices
│   └── schemas.py                 # Schemas Pydantic de validação das respostas
├── dados/
│   ├── Ano-2026.csv               # Despesas da cota parlamentar (CEAP)
│   ├── deputados.csv              # Cadastro base dos parlamentares
│   ├── deputadosOcupacoes.csv     # Histórico profissional dos deputados
│   ├── frentesDeputados.csv       # Frentes parlamentares e membros
│   └── gabinetes.csv              # Partido, UF e gabinete atual (gerado via script)
├── scripts/
│   ├── gerar_gabinetes_csv.py     # Coleta gabinetes da API da Câmara
│   ├── camara_transformacao.py    # Transformação dos CSVs para documentos BSON/JSON
│   └── importar_dados.py          # Importação em lote para o MongoDB
├── .env.example
├── requirements.txt
└── README.md
```

---

## Modelagem das 5 Coleções (MongoDB)

| Coleção | Relacionamento | Chave de Ligação | Descrição |
| :--- | :--- | :--- | :--- |
| **`deputados`** | Principal (com array embutido `urlRedeSocial`) | `id_deputado` | Dados pessoais, legislaturas e redes sociais dos parlamentares. |
| **`gabinetes`** | **1:1** com `deputados` | `id_deputado` | Partido atual (`siglaPartido`), UF representada (`siglaUf`), sala e situação. |
| **`ocupacoes`** | **1:N** com `deputados` | `id_deputado` | Cargos e atividades profissionais exercidas pelos deputados. |
| **`despesas`** | **1:N** com `deputados` | `id_deputado` | Notas fiscais da cota parlamentar (fornecedor, CNPJ/CPF, valor e data). |
| **`frentes`** | **N:N** com `deputados` | `deputados_ids` (array) | Frentes parlamentares e lista de IDs dos deputados integrantes. |

---

## Como Rodar Localmente

### 1. Ativar ambiente e instalar dependências
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 2. Configurar variáveis de ambiente
Crie o arquivo `.env` na raiz a partir do exemplo:
```bash
cp .env.example .env
```
Conteúdo padrão:
```env
MONGO_URI=mongodb://localhost:27017
MONGO_DB=camara_deputados
```

### 3. Importar os dados para o MongoDB
Certifique-se de que o serviço do MongoDB está ativo localmente e execute:
```bash
python -m scripts.importar_dados
```

### 4. Subir a API *(após criar `app/main.py`)*
```bash
uvicorn app.main:app --reload
```
Documentação interativa (Swagger): `http://127.0.0.1:8000/docs`