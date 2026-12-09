# API Câmara dos Deputados — MongoDB + FastAPI (TP3)

Trabalho Prático 3 da disciplina **QXD0099 — Desenvolvimento de Software para Persistência** (UFC Quixadá, Prof. Francisco Victor da Silva Pinheiro).

O projeto coleta dados abertos da Câmara dos Deputados, limpa e transforma os arquivos, grava tudo em **MongoDB** (5 coleções relacionadas) e, no fim, expõe os dados por uma **API REST em FastAPI**, com filtros, paginação, agregações e análises.

> **Escopo da API:** rotas `GET` (consulta). O professor comentou em sala que só seriam exigidas consultas, mas o PDF do trabalho pede também `POST`, `PUT/PATCH` e `DELETE`. **A confirmação por escrito ainda está pendente** (ver [Decisões em aberto](#decisões-em-aberto)). Os métodos de escrita do PyMongo serão demonstrados em `scripts/demo_crud.py`.

---

## Sumário

1. [Status e o que falta fazer](#1-status-e-o-que-falta-fazer)
2. [Fonte dos dados](#2-fonte-dos-dados)
3. [Tecnologias](#3-tecnologias)
4. [Estrutura do repositório](#4-estrutura-do-repositório)
5. [Modelagem dos dados](#5-modelagem-dos-dados)
6. [Limpeza e transformação (ETL)](#6-limpeza-e-transformação-etl)
7. [Instalação e execução](#7-instalação-e-execução)
8. [Rotas da API](#8-rotas-da-api)
9. [Cobertura do enunciado](#9-cobertura-do-enunciado)
10. [Exemplos de consultas e resultados](#10-exemplos-de-consultas-e-resultados)
11. [Análises e visualizações](#11-análises-e-visualizações)
12. [Convenções da equipe](#12-convenções-da-equipe)

---

## 1. Status e o que falta fazer

**Leitura obrigatória para todos os integrantes.** Esta seção diz onde o projeto está e o que cada pessoa pode pegar.

### Pronto

- [x] Ambiente: `requirements.txt`, `.env.example`, `.gitignore`, `app/config.py`.
- [x] Conexão e índices: `app/database.py`.
- [x] Dados brutos em `dados/` (5 CSVs; o sexto, `frentesDetalhes.csv`, vem do script de frentes).
- [x] ETL: `camara_transformacao.py` (limpeza e modelagem) e `importar_dados.py` (carga em lote, idempotente).
- [x] Coletas pela API da Câmara: `gerar_gabinetes_csv.py` e `gerar_frentes_csv.py`.
- [x] Modelos de saída Pydantic: `app/schemas.py`.

### Em andamento (dados)

- [ ] **Passo 9 — Importar as frentes com os detalhes.** Mesclar `dados/frentesDetalhes.csv` na coleção `frentes` (campos `situacao`, `telefone`, `email`, `urlDocumento` e documento embutido `coordenador`) e atualizar `FrenteOut` em `app/schemas.py`. Hoje o importador grava `situacao`, `telefone`, `email` e `keywords` sempre vazios. `keywords` e `urlWebsite` **não** entram: a API devolveu 0 de 1.443 preenchidos.
- [ ] **Passo 10 — Logs de descartes e órfãos** em `importar_dados.py` (despesas sem deputado, ocupações com `id_deputado` inexistente, duplicatas descartadas).
- [ ] **Reimportar do zero e conferir as contagens** (tabela na seção 7).

### A fazer (API e entrega)

| # | Tarefa | Arquivo(s) | Pronto quando |
| :-- | :--- | :--- | :--- |
| 1 | Logging e tratamento de erros | `app/logging_config.py`, `app/main.py` | Erros viram JSON amigável (404, 422, 503) e as operações aparecem no log |
| 2 | Aplicação principal | `app/main.py` | `uvicorn app.main:app` sobe, `/` e `/health` respondem, `/docs` abre |
| 3 | Dependências comuns | `app/dependencias.py` | Paginação (`pagina`, `tamanho`) e validação de `id_deputado` reutilizáveis |
| 4 | Camada de consultas | `app/consultas.py` | Filtros dinâmicos, `sort`, `skip`/`limit`, pipelines de agregação e `$lookup` |
| 5 | Routers de deputados | `app/routers/deputados.py` | 7 rotas de `/deputados` funcionando no `/docs` |
| 6 | Routers de gabinetes, ocupações e frentes | `app/routers/gabinetes.py`, `ocupacoes.py`, `frentes.py` | 5 rotas funcionando |
| 7 | Router de despesas | `app/routers/despesas.py` | `/despesas` com intervalo de datas e faixa de valor |
| 8 | Router de estatísticas | `app/routers/estatisticas.py` | 8 rotas de `/estatisticas/*` funcionando |
| 9 | Módulo de análises e gráficos | `app/analises.py` ou `scripts/gerar_relatorio.py` | PNGs e um relatório HTML gerados em `relatorios/` |
| 10 | Evidência de índice | `scripts/explain_indices.py` | `explain()` antes e depois do índice, com o resultado neste README |
| 11 | Demonstração dos métodos de escrita | `scripts/demo_crud.py` | `insert_one/many`, `update_one/many`, `delete_one/many` e `find_one` executados |
| 12 | Exemplos reais de consultas | este README, seção 10 | Pelo menos 6 requisições com a resposta real |
| 13 | Teste de instalação limpa | — | Clonar, criar venv, instalar, importar e subir a API sem erro, em outra máquina |
| 14 | Roteiro da apresentação | — | Uma parte para cada um dos 3 integrantes |

**Sugestão de divisão em três pessoas** (ajustar entre vocês):

| Integrante | Tarefas |
| :--- | :--- |
| A — base e infraestrutura | Passos 9 e 10, reimportação, tarefas 1, 2 e 3, teste de instalação limpa |
| B — consultas de entidades | Tarefa 4 (parte de filtros e `$lookup`), tarefas 5 e 6 |
| C — despesas e análises | Tarefa 4 (parte de agregações), tarefas 7, 8, 9 e 10 |

Dependências: **4 vem antes de 5 a 8**, e **2 vem antes de qualquer teste no `/docs`**. As tarefas 5, 6, 7 e 8 são independentes entre si.

### Decisões em aberto

1. **Confirmação do professor por escrito** sobre o escopo só `GET`. Se ele exigir escrita, acrescentar `POST /despesas`, `PATCH /gabinetes/{id}` e `DELETE /despesas/{id}`.
2. **Estatística extra** `GET /estatisticas/despesas-por-categoria` (gasto por `tipoDespesa`). Facilita o gráfico mais fácil de explicar. Decidir se entra.
3. **Atributos em `ocupacoes`:** a coleção tem 7 campos além do `_id` (8 contando o `_id`). O PDF pede pelo menos 8. Decidir se contamos o `_id` ou se acrescentamos um campo derivado (por exemplo, `emAndamento`, verdadeiro quando `anoFim` é nulo).
4. **Links exatos de download** dos CSVs usados (seção 2) e **data da coleta**, para preencher na documentação.
5. **Data de entrega e de apresentação.**

---

## 2. Fonte dos dados

Todos os dados são **públicos**, da **Câmara dos Deputados**. O portal informa no FAQ que o uso dos dados não tem restrição (inclusive comercial).

| Dado | Arquivo local | Origem |
| :--- | :--- | :--- |
| Cadastro dos deputados | `dados/deputados.csv` | Portal de Dados Abertos da Câmara — https://dadosabertos.camara.leg.br |
| Ocupações profissionais | `dados/deputadosOcupacoes.csv` | Portal de Dados Abertos da Câmara — https://dadosabertos.camara.leg.br |
| Frentes e seus membros | `dados/frentesDeputados.csv` | Portal de Dados Abertos da Câmara — https://dadosabertos.camara.leg.br |
| Cota parlamentar (CEAP) 2026 | `dados/Ano-2026.csv` | Arquivos anuais da cota — https://www.camara.leg.br/cotas/ |
| Gabinetes (57ª legislatura) | `dados/gabinetes.csv` | **API REST v2**, gerado por `scripts/gerar_gabinetes_csv.py` |
| Detalhes das frentes | `dados/frentesDetalhes.csv` | **API REST v2**, gerado por `scripts/gerar_frentes_csv.py` |

Referências úteis:

- Documentação interativa da API: https://dadosabertos.camara.leg.br/swagger/api.html
- Endpoints usados pelos scripts: `GET /api/v2/deputados?idLegislatura=57`, `GET /api/v2/deputados/{id}` e `GET /api/v2/frentes/{id}`.
- FAQ e licença: https://dadosabertos.camara.leg.br/faq/faq-home.html

> **Preencher:** colar aqui o link exato do download de cada CSV e a data em que foi baixado (pendência 4 da seção 1).

---

## 3. Tecnologias

| Tecnologia | Uso |
| :--- | :--- |
| Python 3.10 ou superior (testado em 3.12 e 3.14) | Linguagem |
| MongoDB | Banco de dados NoSQL de documentos |
| PyMongo | Conexão e operações no MongoDB |
| FastAPI e Uvicorn | API REST e documentação interativa (Swagger) |
| Pydantic | Validação das entradas e das respostas |
| python-dotenv | Leitura do arquivo `.env` |
| Matplotlib | Gráficos do módulo de análises |

---

## 4. Estrutura do repositório

```text
tp03 - persistencia/
├── app/
│   ├── config.py                  # Lê o .env (MONGODB_URI, MONGODB_DB)
│   ├── database.py                # Conexão com o MongoDB e criação de índices
│   ├── schemas.py                 # Modelos Pydantic das respostas
│   ├── main.py                    # (a fazer) Aplicação FastAPI, /, /health, erros e logging
│   ├── consultas.py               # (a fazer) Filtros, paginação e pipelines de agregação
│   ├── dependencias.py            # (a fazer) Paginação e validação de ids
│   ├── logging_config.py          # (a fazer) Configuração dos logs
│   └── routers/                   # (a fazer)
│       ├── deputados.py
│       ├── gabinetes.py
│       ├── ocupacoes.py
│       ├── despesas.py
│       ├── frentes.py
│       └── estatisticas.py
├── dados/
│   ├── deputados.csv
│   ├── deputadosOcupacoes.csv
│   ├── frentesDeputados.csv
│   ├── Ano-2026.csv
│   ├── gabinetes.csv              # gerado por gerar_gabinetes_csv.py
│   └── frentesDetalhes.csv        # gerado por gerar_frentes_csv.py
├── scripts/
│   ├── camara_transformacao.py    # Limpeza e montagem dos documentos
│   ├── importar_dados.py          # Carga em lote no MongoDB
│   ├── gerar_gabinetes_csv.py     # Coleta gabinetes pela API da Câmara
│   ├── gerar_frentes_csv.py       # Coleta detalhes das frentes pela API da Câmara
│   ├── demo_crud.py               # (a fazer) Demonstra os métodos de escrita do PyMongo
│   ├── explain_indices.py         # (a fazer) Evidência de uso dos índices
│   └── gerar_relatorio.py         # (a fazer) Gráficos e relatório
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

**Como as peças se ligam:** `.env` → `config.py` → `database.py` (`get_db`) → `consultas.py` → `routers/*` → `main.py`. Os `schemas.py` validam o que sai de cada rota. A carga de dados é separada: `camara_transformacao.py` → `importar_dados.py` → MongoDB.

---

## 5. Modelagem dos dados

Banco: `camara_deputados`. Cinco coleções ligadas pelo campo **`id_deputado`** (sempre **texto**, por exemplo `"220686"`, nunca número).

```mermaid
erDiagram
  DEPUTADOS ||--o| GABINETES : "1:1"
  DEPUTADOS ||--o{ OCUPACOES : "1:N"
  DEPUTADOS ||--o{ DESPESAS : "1:N"
  DEPUTADOS }o--o{ FRENTES : "N:N"
  FRENTES }o--o| DEPUTADOS : "coordenador"
  DEPUTADOS {
    string id_deputado PK
    string nome
    date dataNascimento
    string ufNascimento
    string siglaSexo
    list urlRedeSocial
  }
  GABINETES {
    string id_deputado FK
    string siglaPartido
    string siglaUf
    string predio
    string sala
  }
  OCUPACOES {
    string id_deputado FK
    string titulo
    string entidade
    int anoInicio
    int anoFim
  }
  DESPESAS {
    string id_deputado FK
    int ano
    int mes
    string tipoDespesa
    float valorLiquido
    date dataDocumento
  }
  FRENTES {
    string id_frente PK
    string titulo
    int idLegislatura
    string situacao
    list deputados_ids FK
    doc coordenador
  }
```

### Coleções e atributos

Contagens esperadas depois da importação (medidas nos CSVs).

#### `deputados` — 7.890 documentos

Todos os deputados do cadastro (históricos e atuais). `_id`: `camara_<id>`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_deputado` | string | Identificador (extraído da `uri`) |
| `uri` | string | Endereço do deputado na API da Câmara |
| `nome` | string | Nome parlamentar |
| `nomeCivil` | string | Nome civil |
| `cpf` | string | CPF, como publicado pela Câmara |
| `siglaSexo` | string | `M` ou `F` |
| `idLegislaturaInicial`, `idLegislaturaFinal` | int | Primeira e última legislatura |
| `urlRedeSocial` | array de string | **Embutido:** perfis em redes sociais |
| `urlWebsite` | string | Site do deputado |
| `dataNascimento`, `dataFalecimento` | Date | Datas (BSON Date) |
| `ufNascimento`, `municipioNascimento` | string | Naturalidade |

#### `gabinetes` — 648 documentos

Deputados da 57ª legislatura. `_id`: `gab_<id>`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_deputado` | string | **Referência** a `deputados` (1:1) |
| `nome` | string | Nome do gabinete |
| `siglaPartido`, `siglaUf` | string | Partido e UF representada |
| `predio`, `sala`, `andar` | string | Localização |
| `telefone`, `email` | string | Contato |
| `situacao` | string | Exercício, Suplência etc. |

#### `ocupacoes` — 37.506 documentos

`_id`: `ocup_<id>_<hash>`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_deputado` | string | **Referência** a `deputados` (1:N) |
| `titulo` | string | Cargo ou atividade |
| `entidade` | string | Empresa ou instituição |
| `entidadeUF`, `entidadePais` | string | Local da entidade |
| `anoInicio`, `anoFim` | int | Período (`anoFim` pode ser nulo) |

#### `despesas` — 130.548 documentos

Cota parlamentar (CEAP) de 2026. `_id`: `desp_<hash>`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_deputado` | string | **Referência** a `deputados` (1:N) |
| `ano`, `mes` | int | Competência |
| `tipoDespesa` | string | Categoria (passagens, combustível, divulgação...) |
| `nomeFornecedor`, `cnpjCpfFornecedor` | string | Fornecedor |
| `valorDocumento`, `valorLiquido` | float | Valor bruto e líquido |
| `dataDocumento` | Date | Data de emissão (nula em ~2,3% das linhas) |
| `urlDocumento` | string | Link da nota |

#### `frentes` — 1.443 documentos

`_id`: `frente_<id>`. *(Os campos de detalhe dependem do passo 9.)*

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_frente`, `titulo`, `idLegislatura` | string, string, int | Identificação |
| `situacao` | string | Histórico de tramitação em texto livre (**não** é uma categoria) |
| `telefone`, `email` | string | Contato (e-mail em ~49% das frentes) |
| `urlDocumento` | string | Documento de criação (~85%) |
| `coordenador` | documento | **Embutido:** `id_deputado`, `nome`, `siglaPartido`, `siglaUf` |
| `deputados_ids` | array de string | **Referências** aos membros (N:N) |

### Relacionamentos e justificativas

| Relação | Tipo | Implementação | Cobertura medida |
| :--- | :--- | :--- | :--- |
| `deputados` e `gabinetes` | 1:1 | Referência (`gabinetes.id_deputado`) | 648 de 648 existem em `deputados` |
| `deputados` e `ocupacoes` | 1:N | Referência | 11 linhas órfãs na fonte, ignoradas |
| `deputados` e `despesas` | 1:N | Referência | 565 de 565 deputados existem |
| `deputados` e `frentes` | N:N | Lista `deputados_ids` na frente | 1.479 de 1.480 ids existem |
| `frentes` e coordenador | 1:1 | **Embutido** (`coordenador`) | 1.131 de 1.131 ids existem |
| `deputados` e redes sociais | 1:N | **Embutido** (`urlRedeSocial`) | — |

**Por que cada escolha:**

- **Gabinete por referência.** Só 648 dos 7.890 deputados têm gabinete. Embutir deixaria 7.242 documentos com campo vazio.
- **Despesas por referência.** Crescem todo ano e as consultas por data, fornecedor e categoria atravessam todos os deputados, então precisam de índice próprio.
- **Frentes com lista de ids.** Uma frente tem centenas de membros e cada deputado está em várias frentes. Embutir duplicaria dados.
- **`coordenador` embutido.** É sempre lido junto com a frente. O `id_deputado` dentro dele ainda permite um `$lookup` até `deputados`. Em 311 frentes o coordenador tem nome, mas não id, e o id fica nulo.
- **`urlRedeSocial` embutida.** Lista pequena que pertence ao deputado e é usada com `$unwind` nas estatísticas.

### Índices (`app/database.py`)

| Coleção | Índices |
| :--- | :--- |
| `deputados` | `id_deputado`; `nome`; (`ufNascimento`, `siglaSexo`); `dataNascimento`; (`idLegislaturaInicial`, `idLegislaturaFinal`) |
| `gabinetes` | `id_deputado`; (`siglaUf`, `siglaPartido`) |
| `ocupacoes` | `id_deputado`; `anoInicio` |
| `despesas` | (`id_deputado`, `ano`, `mes`); `tipoDespesa`; **`dataDocumento`** (consultas por intervalo de datas) |
| `frentes` | `id_frente`; `deputados_ids` (multikey); `idLegislatura` |

> A evidência de que o índice melhora uma consulta (`explain()`, antes e depois) será colocada na seção 10.

---

## 6. Limpeza e transformação (ETL)

Feito em `scripts/camara_transformacao.py`.

- **Valores ausentes:** textos vazios, `NA`, `NULL`, `#NULO#` e similares viram `None`.
- **Datas** viram `datetime` (gravadas como BSON Date), para permitir consultas por intervalo. Datas inválidas viram `None`.
- **Chave das despesas.** O `ideDocumento` **não** identifica uma linha: vale `0` em todas as despesas de telefonia, e uma mesma nota pode ser desdobrada em categorias diferentes. A chave `_id` é um hash de 15 campos que distinguem cada linha. Com ela, nenhuma das 130.548 linhas se perde, e a soma do valor líquido bate com a do CSV (R$ 165.238.501,61).
- **Despesas sem deputado** (637 linhas, em geral lideranças e órgãos) são descartadas, pois não têm `ideCadastro`.
- **Ocupações duplicadas** (374 linhas idênticas na fonte) são consolidadas pela chave.
- **Frentes:** as 262.272 linhas de `frentesDeputados.csv` (uma por deputado e frente) são consolidadas em 1.443 documentos, com a lista de ids dos membros.
- **Carga idempotente:** `ReplaceOne` com `upsert=True` em lotes. Rodar de novo não duplica nada.

---

## 7. Instalação e execução

### Pré-requisitos

- Python 3.10 ou superior
- MongoDB rodando localmente (ou uma URI do Atlas)

### 1. Ambiente virtual e dependências

```bash
python3 -m venv venv
source venv/bin/activate        # no Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Variáveis de ambiente

```bash
cp .env.example .env
```

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=camara_deputados
```

> Os nomes são exatamente `MONGODB_URI` e `MONGODB_DB`. Qualquer outro nome é ignorado e a aplicação volta a usar o MongoDB local, sem avisar.

### 3. Importar os dados

```bash
python -m scripts.importar_dados
```

Opções úteis:

```bash
python -m scripts.importar_dados --colecao despesas --limite 100   # teste rápido
```

O importador cria os índices no final.

**Conferência das contagens** (no Compass ou no `mongosh`):

| Coleção | Esperado |
| :--- | :--- |
| `deputados` | 7.890 |
| `gabinetes` | 648 |
| `ocupacoes` | 37.506 |
| `despesas` | 130.548 (com `dataDocumento` do tipo `Date`) |
| `frentes` | 1.443 |

### 4. Reimportar do zero

O importador não apaga nada. Para recomeçar, apague o banco antes:

```bash
python -c "from app.database import get_client; from app.config import mongo_db_name; get_client().drop_database(mongo_db_name()); print('banco apagado')"
python -m scripts.importar_dados
```

### 5. Regerar os CSVs pela API (opcional)

Só é necessário se quiser atualizar os dados. Precisa de internet.

```bash
python -m scripts.gerar_gabinetes_csv     # ~2 minutos
python -m scripts.gerar_frentes_csv       # ~5 minutos, salva a cada 100 e retoma de onde parou
```

### 6. Subir a API *(depois de criar `app/main.py`)*

```bash
uvicorn app.main:app --reload
```

Documentação interativa (Swagger): http://127.0.0.1:8000/docs

---

## 8. Rotas da API

**22 rotas `GET`.** Todas as listagens aceitam:

- `pagina` e `tamanho` (viram `skip()` e `limit()`); a resposta traz `total`, `pagina`, `tamanho`, `total_paginas` e `itens`;
- `ordenar_por` e `ordem` (viram `sort()`).

Erros: **404** registro inexistente, **422** parâmetro inválido (por exemplo, um id não numérico) e **503** MongoDB fora do ar.

### Sistema (`app/main.py`)

| Rota | O que faz |
| :--- | :--- |
| `GET /` | Nome e versão da API e atalhos para `/docs` e as rotas principais. Não acessa o banco. |
| `GET /health` | Testa o MongoDB (`ping`) e conta os documentos das 5 coleções. Responde 503 se o banco cair. |

### Deputados (`app/routers/deputados.py`)

| Rota | Parâmetros | O que faz e recursos do MongoDB |
| :--- | :--- | :--- |
| `GET /deputados` | `nome`, `uf`, `sexo`, `partido`, `legislatura`, `nascimento_de`, `nascimento_ate` | Lista deputados. `$regex` no nome (em `nome` ou `nomeCivil`, com `$or`), `$gte`/`$lte` em datas e legislatura. O partido vive em `gabinetes`: a rota busca os ids lá e filtra com `$in`. |
| `GET /deputados/comparar` | `ids` (vários), `ano` | Compara deputados lado a lado (gasto, ticket médio, maior categoria, redes, ocupações e frentes) e mostra as frentes em comum. `aggregate` em `despesas` mais consultas nas outras coleções. |
| `GET /deputados/{id}` | — | Perfil completo. `aggregate` com `$lookup` para `gabinetes`, `ocupacoes`, `frentes` e `despesas` (limitadas às mais recentes). |
| `GET /deputados/{id}/gabinete` | — | Gabinete atual. `find_one`. 404 para deputados sem gabinete. |
| `GET /deputados/{id}/ocupacoes` | — | Histórico profissional, do mais recente ao mais antigo. |
| `GET /deputados/{id}/despesas` | `ano`, `mes`, `tipo`, `data_inicio`, `data_fim`, `valor_min`, `valor_max` | Notas do deputado. `$gte`/`$lte` em `dataDocumento` e `valorLiquido`. |
| `GET /deputados/{id}/frentes` | — | Frentes de que participa. `find` por `deputados_ids` (índice multikey). |

> `/deputados/comparar` deve ser declarada **antes** de `/deputados/{id}`, senão o FastAPI trata "comparar" como um id e responde 422.

### Coleções secundárias

| Rota | Parâmetros | O que faz e recursos do MongoDB |
| :--- | :--- | :--- |
| `GET /gabinetes` | `partido`, `uf`, `predio`, `andar`, `situacao`, `situacao_diferente_de` | Lista gabinetes. Igualdade e `$ne`. |
| `GET /ocupacoes` | `cargo`, `entidade`, `uf` | Busca em todos os deputados. `$regex` em `titulo` e `entidade`. |
| `GET /despesas` | `fornecedor`, `cnpj_cpf`, `tipo`, `ano`, `mes`, `valor_min`, `valor_max`, `data_inicio`, `data_fim` | Notas em toda a base. `$regex` no fornecedor, `$gte`/`$lte`, `$and`. Usa o índice de `dataDocumento`. |
| `GET /frentes` | `titulo`, `legislatura` | Lista frentes. `$regex` no título. |
| `GET /frentes/{id}` | — | Frente com todos os membros e o coordenador. `aggregate` com `$lookup` de `deputados_ids` para `deputados` (N:N). |

### Estatísticas (`app/routers/estatisticas.py`)

| Rota | O que responde | Pipeline |
| :--- | :--- | :--- |
| `GET /estatisticas/deputados-por-uf` | Deputados por estado; `base=nascimento` (padrão) ou `base=representacao` | `$group`, `$sort` |
| `GET /estatisticas/ranking-despesas` | Quem mais gastou no ano (total, notas, ticket médio) | `$match`, `$group` (`$sum`, `$avg`), `$sort`, `$limit`, `$lookup`, `$project` |
| `GET /estatisticas/despesas-por-partido` | Por partido: gasto total, notas, deputados com despesa e média por deputado | `$group`, `$lookup`, `$group` |
| `GET /estatisticas/top-fornecedores` | Quem mais recebeu da cota e quantos deputados atendeu | `$group` com `$addToSet`, `$project` com `$size`, `$sort`, `$limit` |
| `GET /estatisticas/despesas-por-mes` | Evolução mensal do valor bruto e do líquido | `$group`, `$sort` |
| `GET /estatisticas/redes-sociais` | Perfis por plataforma (conta perfis, não pessoas) | `$unwind`, `$group`, `$sort` |
| `GET /estatisticas/bancadas-por-genero` | Distribuição de sexo por partido (só os 648 atuais) | `$lookup`, `$group` |
| `GET /estatisticas/frentes-mais-numerosas` | Frentes com mais integrantes | `$project` com `$size`, `$sort`, `$limit` |

> As despesas cobrem apenas 2026. Os gráficos por mês mostram um único ano; não há série histórica.

---

## 9. Cobertura do enunciado

| Exigência do PDF | Onde está |
| :--- | :--- |
| Fonte de dados aberta e citada | Seção 2 |
| Pelo menos 5 coleções com 8 atributos | Seção 5 (ver pendência 3 da seção 1, sobre `ocupacoes`) |
| Relacionamentos 1:1, 1:N e N:N com justificativa | Seção 5 |
| Conexão com PyMongo e importação dos dados | `app/database.py`, `scripts/importar_dados.py` |
| `insert_*`, `update_*`, `delete_*`, `find`, `find_one` | `importar_dados.py` usa `bulk_write`; o restante em `scripts/demo_crud.py` *(a fazer)* |
| Índice que otimize uma consulta | Seção 5, evidência na seção 10 *(a fazer)* |
| `GET` de listagem e de registro específico | Seção 8 |
| `POST`, `PUT/PATCH` | **Pendente de confirmação do professor** |
| Consulta por intervalo de datas | `/despesas` e `/deputados/{id}/despesas` |
| `$gt`, `$gte`, `$lt`, `$lte`, `$ne`, `$in` | `/deputados`, `/gabinetes`, `/despesas` |
| `$and`, `$or`, `$regex` | `/deputados`, `/despesas`, `/ocupacoes`, `/frentes` |
| `sort`, `limit`, `skip` | Todas as listagens |
| `aggregate` com `$match`, `$group`, `$sort`, `$project` | `/estatisticas/*` |
| `$lookup` | `/deputados/{id}`, `/frentes/{id}` e quatro estatísticas |
| Modelos Pydantic e códigos HTTP | `app/schemas.py`, tratamento de erros em `app/main.py` |
| Logging e tratamento de exceções | `app/logging_config.py` e `app/main.py` *(a fazer)* |
| Análises e gráficos | Seção 11 *(a fazer)* |
| Teste dos endpoints pelo `/docs` | Swagger do FastAPI |
| Apresentação em sala | Tarefa 14 da seção 1 |

---

## 10. Exemplos de consultas e resultados

*(A preencher depois que a API estiver no ar. Para cada exemplo: a requisição, o trecho do MongoDB que ela executa e a resposta real.)*

Modelo para cada exemplo:

````markdown
#### Despesas de janeiro de 2026 acima de R$ 1.000

Requisição:

    GET /despesas?data_inicio=2026-01-01&data_fim=2026-01-31&valor_min=1000&ordenar_por=valorLiquido&ordem=desc&tamanho=3

Consulta executada:

    db.despesas.find({"dataDocumento": {"$gte": ISODate("2026-01-01"), "$lte": ISODate("2026-01-31")},
                      "valorLiquido": {"$gte": 1000}}).sort("valorLiquido", -1).limit(3)

Resposta: (colar o JSON real)
````

Exemplos a documentar:

1. Intervalo de datas e faixa de valor (`/despesas`).
2. Busca por regex no fornecedor (`/despesas?fornecedor=...`).
3. Perfil completo com `$lookup` (`/deputados/{id}`).
4. Frente com membros, N:N (`/frentes/{id}`).
5. Ranking de gastos (`/estatisticas/ranking-despesas`).
6. Gasto por partido, com `$lookup` dentro de agregação.
7. `explain()` da consulta por data, sem e com o índice de `dataDocumento`.

---

## 11. Análises e visualizações

*(A fazer — tarefa 9.)* Módulo que usa as agregações do MongoDB e gera, em `relatorios/`:

- gasto por mês em 2026;
- ranking de gasto por partido;
- principais fornecedores;
- distribuição de gênero por partido.

Saída: imagens PNG (Matplotlib) e um relatório HTML com os gráficos e a leitura de cada um.

---

## 12. Convenções da equipe

### Commits (Conventional Commits)

```text
tipo(escopo): descrição curta em minúsculas
```

| Tipo | Quando usar | Exemplo |
| :--- | :--- | :--- |
| `feat` | Funcionalidade nova | `feat(api): rotas de despesas com filtro por data` |
| `fix` | Correção de erro | `fix(etl): chave unica das despesas` |
| `refactor` | Mudança interna sem alterar o comportamento | `refactor(etl): remove campo sempre nulo` |
| `docs` | Documentação | `docs(readme): exemplos de consultas` |
| `chore` | Ambiente, dependências, configuração | `chore: adiciona regras ao gitignore` |

### Regras

- Não versionar `.env`, `venv/` nem `__pycache__/` (já estão no `.gitignore`).
- O `id_deputado` é **sempre texto**.
- Nenhuma consulta ao MongoDB fora de `app/consultas.py`; os routers só chamam as funções de lá.
- Cada rota nova deve aparecer e funcionar no `/docs` antes do commit.
- Antes de mexer em um arquivo que outro integrante está editando, combinar no grupo.