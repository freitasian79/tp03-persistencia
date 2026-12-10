# API Câmara dos Deputados — MongoDB + FastAPI (TP3)

Trabalho Prático 3 da disciplina **QXD0099 — Desenvolvimento de Software para Persistência** (UFC Quixadá, Prof. Francisco Victor da Silva Pinheiro).

O projeto coleta dados abertos da Câmara dos Deputados, limpa e transforma os arquivos, grava tudo em **MongoDB** (5 coleções relacionadas) e, no fim, expõe os dados por uma **API REST em FastAPI**, com filtros, paginação, agregações e análises.

> **Escopo da API:** rotas `GET` (consulta). O professor comentou em sala que só seriam exigidas consultas, mas o PDF do trabalho pede também `POST`, `PUT/PATCH` e `DELETE`. **A confirmação por escrito ainda está pendente** (ver [Decisões em aberto](#decisões-em-aberto)). Os métodos de escrita do PyMongo estão demonstrados em `scripts/demo_crud.py`.

---

## Sumário

1. [Status do projeto](#1-status-do-projeto)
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
13. [Roteiro da apresentação](#13-roteiro-da-apresentação)

---

## 1. Status do projeto

Escopo técnico de consultas concluído e validado em **10/12/2026**.

- [x] Configuração, conexão, índices, logging e tratamento de erros 404, 422 e 503.
- [x] ETL das cinco coleções, com detalhes das frentes, coordenador embutido e datas BSON.
- [x] Chave de ocupações corrigida para preservar diferenças de UF e país; `uri` mantida como oitavo atributo além do `_id`.
- [x] Logs de descartes, duplicatas e referências órfãs; contagens conferidas após duas importações completas.
- [x] 22 rotas GET: 2 de sistema, 7 de deputados, 5 de coleções secundárias e 8 de estatísticas.
- [x] Filtros, paginação, ordenação, agregações, relacionamentos com `$lookup` e modelos Pydantic.
- [x] Quatro gráficos PNG, relatório HTML e dados das análises em `relatorios/`.
- [x] Demonstração CRUD e comparação de índices executadas em coleções temporárias.
- [x] Seis exemplos reais de consultas, evidência do índice e roteiro para três integrantes.
- [x] Instalação limpa a partir de clone local do código, em contêiner Python 3.12.16: dependências sem conflitos, importação completa, 25 testes e 22 rotas por HTTP. Também validado em Python 3.15.2, com MongoDB 8.0.40.

O HTML de `/docs`, o OpenAPI e as operações foram verificados por HTTP. A inspeção visual do Swagger no navegador integrado não foi possível porque o serviço de navegação estava indisponível.

### Decisões em aberto

1. **Confirmação do professor por escrito** sobre o escopo só GET. A API não implementa `POST`, `PUT/PATCH` ou `DELETE`; os métodos de escrita estão demonstrados no script CRUD. Se a exigência mudar, essas rotas precisam ser acrescentadas.
2. **Data original da coleta** dos CSVs: não consta no histórico; não foi inferida a partir da data dos commits. Os links oficiais foram conferidos em 10/12/2026.
3. **Datas da entrega e da apresentação**, não informadas no repositório.

A rota extra de despesas por categoria ficou fora do escopo das oito estatísticas.

---

## 2. Fonte dos dados

Dados públicos da **Câmara dos Deputados**, disponibilizados pelo portal de Dados Abertos. Os quatro links de download abaixo responderam HTTP 200 em **10/12/2026**; os caminhos também estão documentados na [seção de arquivos da Câmara](https://dadosabertos.camara.leg.br/swagger/api.html?tab=staticfile).

| Dado | Arquivo local | Origem |
| :--- | :--- | :--- |
| Cadastro dos deputados | `dados/deputados.csv` | [Download CSV](https://dadosabertos.camara.leg.br/arquivos/deputados/csv/deputados.csv) |
| Ocupações profissionais | `dados/deputadosOcupacoes.csv` | [Download CSV](https://dadosabertos.camara.leg.br/arquivos/deputadosOcupacoes/csv/deputadosOcupacoes.csv) |
| Frentes e seus membros | `dados/frentesDeputados.csv` | [Download CSV](https://dadosabertos.camara.leg.br/arquivos/frentesDeputados/csv/frentesDeputados.csv) |
| Cota parlamentar de 2026 | `dados/Ano-2026.csv` | [Download ZIP com CSV](https://www.camara.leg.br/cotas/Ano-2026.csv.zip) |
| Gabinetes da 57ª legislatura | `dados/gabinetes.csv` | API v2, por `scripts/gerar_gabinetes_csv.py` |
| Detalhes das frentes | `dados/frentesDetalhes.csv` | API v2, por `scripts/gerar_frentes_csv.py` |

Os scripts usam `GET /api/v2/deputados?idLegislatura=57`, `GET /api/v2/deputados/{id}` e `GET /api/v2/frentes/{id}`. Referências: [documentação da API](https://dadosabertos.camara.leg.br/swagger/api.html) e [FAQ](https://dadosabertos.camara.leg.br/faq/faq-home.html).

A **data original da coleta não foi registrada**. As contagens e exemplos deste README usam os CSVs versionados no projeto; downloads atuais podem ter conteúdo e contagens diferentes. A base de despesas disponível cobre janeiro a novembro de 2026, sem estimativa para meses ausentes.

---

## 3. Tecnologias

| Tecnologia | Uso |
| :--- | :--- |
| Python 3.11 ou superior (validado em 3.12.16 e 3.15.2) | Linguagem |
| MongoDB (validado em 8.0.40) | Banco de dados NoSQL de documentos |
| PyMongo | Conexão e operações no MongoDB |
| FastAPI e Uvicorn | API REST e documentação interativa (Swagger) |
| Pydantic | Validação das entradas e das respostas |
| python-dotenv | Leitura do arquivo `.env` |
| Matplotlib | Gráficos do módulo de análises |

---

## 4. Estrutura do repositório

```text
tp03-persistencia/
├── app/
│   ├── config.py
│   ├── database.py
│   ├── schemas.py
│   ├── main.py
│   ├── dependencias.py
│   ├── logging_config.py
│   ├── consultas_deputados.py
│   ├── consultas_despesas.py
│   ├── consultas_estatisticas.py
│   ├── consultas_frentes.py
│   ├── consultas_gabinetes.py
│   ├── consultas_ocupacoes.py
│   ├── rotas_deputados.py
│   ├── rotas_despesas.py
│   ├── rotas_estatisticas.py
│   ├── rotas_frentes.py
│   ├── rotas_gabinetes.py
│   └── rotas_ocupacoes.py
├── dados/                         # Os seis CSVs versionados
├── scripts/
│   ├── camara_transformacao.py
│   ├── importar_dados.py
│   ├── gerar_gabinetes_csv.py
│   ├── gerar_frentes_csv.py
│   ├── demo_crud.py
│   ├── explain_indices.py
│   └── gerar_relatorio.py
├── tests/
│   ├── test_api.py
│   ├── test_etl.py
│   └── test_demonstracoes.py
├── relatorios/                    # PNGs, HTML e evidências JSON
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

**Fluxo da API:** `.env` → `config.py` → `database.py` (`get_db`) → `consultas_*.py` → `rotas_*.py` → `main.py`. Os schemas Pydantic validam as respostas. A carga é separada: `camara_transformacao.py` → `importar_dados.py` → MongoDB. Os routers não fazem consultas diretamente.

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

#### `ocupacoes` — 37.864 documentos

`_id`: `ocup_<id>_<hash>`.

| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `id_deputado` | string | **Referência** a `deputados` (1:N) |
| `uri` | string | URI do deputado, preservada da fonte |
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

`_id`: `frente_<id>`. Detalhes mesclados de `frentesDetalhes.csv`.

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
| `deputados` e `frentes` | N:N | Lista `deputados_ids` na frente | 1.479 ids válidos; 256 referências vazias/inexistentes descartadas |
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

> A comparação real de `explain()`, sem e com o índice, está na seção 10 e em `relatorios/explain_indices.json`. A criação de índices também remove o índice antigo com o erro `dataDocumeto_1`.

---

## 6. Limpeza e transformação (ETL)

Feito em `scripts/camara_transformacao.py`.

- **Valores ausentes:** textos vazios, `NA`, `NULL`, `#NULO#` e similares viram `None`.
- **Datas** viram `datetime` (gravadas como BSON Date), para permitir consultas por intervalo. Datas inválidas viram `None`.
- **Chave das despesas.** O `ideDocumento` **não** identifica uma linha: vale `0` em todas as despesas de telefonia, e uma mesma nota pode ser desdobrada em categorias diferentes. A chave `_id` é um hash de 15 campos que distinguem cada linha. Com ela, nenhuma das 130.548 linhas se perde, e a soma do valor líquido bate com a do CSV (R$ 165.238.501,61).
- **Despesas sem deputado** (637 linhas, em geral lideranças e órgãos) são descartadas, pois não têm `ideCadastro`.
- **Ocupações:** 37.880 linhas originam 37.864 documentos após descartar 5 duplicatas e 11 órfãos. A chave considera também `entidadeUF` e `entidadePais`: a chave anterior confundia 369 registros com dados diferentes. O campo `uri` completa oito atributos além do `_id`.
- **Frentes:** 262.272 linhas são consolidadas em 1.443 documentos, com detalhes e coordenador embutido. São removidas 256 referências sem cadastro e 3 membros repetidos. As 212 frentes sem membros válidos são preservadas. `keywords` e `urlWebsite`, vazios na fonte de detalhes, não são importados.
- **Logs:** o importador resume descartes por motivo, duplicatas e referências órfãs. Coleções relacionadas exigem que `deputados` tenha sido importada primeiro.
- **Carga idempotente:** `ReplaceOne` com `upsert=True` em lotes. Rodar de novo não duplica nada.

---

## 7. Instalação e execução

### Pré-requisitos

- Python **3.11 ou superior**: FastAPI e PyMongo nas versões fixadas exigem pelo menos 3.11.
- MongoDB local ou Atlas. Validação realizada com MongoDB 8.0.40.

### 1. Ambiente virtual e dependências

Na raiz do repositório:

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

Para testes, instalar `pip install -r requirements-dev.txt`, que também inclui as dependências da aplicação.

### 2. Banco e variáveis de ambiente

Se preferir MongoDB em Docker:

```bash
docker run -d --name mongo-camara -p 127.0.0.1:27017:27017 mongo:8.0
cp .env.example .env
```

Com MongoDB já instalado, basta copiar o `.env.example` e ajustar a conexão:

```env
MONGODB_URI=mongodb://localhost:27017
MONGODB_DB=camara_deputados
```

Os nomes são exatamente `MONGODB_URI` e `MONGODB_DB`.

### 3. Importar e conferir

```bash
python -m scripts.importar_dados
```

A importação completa segue a ordem de dependência das coleções e cria os índices. Os detalhes das frentes devem estar em `dados/frentesDetalhes.csv`. Depois de carregar os deputados, uma importação parcial pode ser feita com:

```bash
python -m scripts.importar_dados --colecao despesas --limite 100
```

| Coleção | Documentos após a carga completa |
| :--- | ---: |
| `deputados` | 7.890 |
| `gabinetes` | 648 |
| `ocupacoes` | 37.864 |
| `despesas` | 130.548 |
| `frentes` | 1.443 |

Há 127.491 despesas com `dataDocumento` BSON Date; as demais têm data nula. A soma de `valorLiquido` é **R$ 165.238.501,61**. Duas cargas completas mantiveram essas contagens e o total.

### 4. Reimportar do zero

A chave das ocupações mudou. **Bancos carregados com a chave antiga precisam de uma carga em banco novo**, pois o importador não remove documentos antigos. Exemplo:

```bash
MONGODB_DB=camara_deputados_nova python -m scripts.importar_dados
MONGODB_DB=camara_deputados_nova uvicorn app.main:app --reload
```

Depois de conferir as contagens, atualizar `MONGODB_DB` no `.env` para usar o novo banco. Cargas repetidas com a chave atual são idempotentes.

### 5. Regerar os CSVs pela API (opcional)

```bash
python -m scripts.gerar_gabinetes_csv
python -m scripts.gerar_frentes_csv
```

Esses comandos precisam de internet e atualizam os arquivos locais. A coleta de frentes salva por lote e pode ser retomada.

### 6. Subir a API

```bash
uvicorn app.main:app --reload
```

Swagger: http://127.0.0.1:8000/docs. Saúde e contagens: http://127.0.0.1:8000/health.

### 7. Testes e evidências

```bash
pip install -r requirements-dev.txt
TP03_TEST_MONGODB_URI=mongodb://localhost:27017 python -m unittest discover -s tests -v
python -m scripts.demo_crud
python -m scripts.explain_indices --inicio 2026-01-01 --fim 2026-01-31
python -m scripts.gerar_relatorio --ano 2026
```

Os testes criam bancos `tp03_teste_<uuid>` e os removem ao terminar. Sem `TP03_TEST_MONGODB_URI`, os testes de integração são ignorados. O CRUD usa coleção temporária; a comparação de índices usa uma cópia temporária das despesas, preservando os índices originais.

Em **10/12/2026**, um clone local do código foi montado somente para leitura em `python:3.12-slim`, com venv novo: `pip check` sem conflitos, importação das cinco coleções, **25 testes aprovados**, execução dos três scripts de demonstração/relatório e **22 rotas GET com HTTP 200**. O contêiner usou Python 3.12.16 e MongoDB 8.0.40. A execução local também passou em Python 3.15.2. A validação usou dois ambientes de execução na mesma máquina.

---

## 8. Rotas da API

**22 rotas `GET`.** As listagens paginadas de entidades aceitam:

- `pagina` e `tamanho` (viram `skip()` e `limit()`); a resposta traz `total`, `pagina`, `tamanho`, `total_paginas` e `itens`;
- `ordenar_por` e `ordem` (viram `sort()`).

O padrão é `pagina=1`, `tamanho=20` (máximo 100) e `ordem=asc`; ocupações usam `anoInicio` decrescente por padrão. Um campo de ordenação desconhecido usa o campo padrão da coleção. Datas usam `AAAA-MM-DD`, incluindo todo o dia final; faixas invertidas retornam 422. O filtro de partido ignora diferenças de caixa, inclusive `PCdoB`. Estatísticas retornam listas de agregados, com `limite` de 1 a 100 nos rankings.

Erros: **404** registro inexistente, **422** parâmetro inválido (por exemplo, um id não numérico) e **503** MongoDB fora do ar.

### Sistema (`app/main.py`)

| Rota | O que faz |
| :--- | :--- |
| `GET /` | Nome e versão da API e atalhos para `/docs` e as rotas principais. Não acessa o banco. |
| `GET /health` | Testa o MongoDB (`ping`) e conta os documentos das 5 coleções. Responde 503 se o banco cair. |

### Deputados (`app/rotas_deputados.py`)

| Rota | Parâmetros | O que faz e recursos do MongoDB |
| :--- | :--- | :--- |
| `GET /deputados` | `nome`, `uf`, `sexo`, `partido`, `legislatura`, `nascimento_de`, `nascimento_ate` | Lista deputados. `$regex` no nome (em `nome` ou `nomeCivil`, com `$or`), `$gte`/`$lte` em datas e legislatura. O partido vive em `gabinetes`: a rota busca os ids lá e filtra com `$in`. |
| `GET /deputados/comparar` | `ids` (2 a 5 distintos), `ano` | Compara deputados lado a lado (gasto, ticket médio, maior categoria, redes, ocupações e frentes) e mostra as frentes em comum. `aggregate` em `despesas` mais consultas nas outras coleções. |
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

### Estatísticas (`app/rotas_estatisticas.py`)

| Rota | O que responde | Pipeline |
| :--- | :--- | :--- |
| `GET /estatisticas/deputados-por-uf` | Deputados por estado; `base=nascimento` (padrão) ou `base=representacao` | `$group`, `$sort` |
| `GET /estatisticas/ranking-despesas` | Quem mais gastou no ano (total, notas, ticket médio) | `$match`, `$group` (`$sum`, `$avg`), `$sort`, `$limit`, `$lookup`, `$project` |
| `GET /estatisticas/despesas-por-partido` | Por partido: gasto total, notas, deputados com despesa e média por deputado | `$group`, `$lookup`, `$group` |
| `GET /estatisticas/top-fornecedores` | Quem mais recebeu da cota e quantos deputados atendeu | `$group` com `$addToSet`, `$project` com `$size`, `$sort`, `$limit` |
| `GET /estatisticas/despesas-por-mes` | Evolução mensal do valor bruto e do líquido | `$group`, `$sort` |
| `GET /estatisticas/redes-sociais` | Perfis por plataforma (conta perfis, não pessoas) | `$unwind`, `$group`, `$sort` |
| `GET /estatisticas/bancadas-por-genero` | Distribuição de sexo por partido (648 gabinetes da 57ª legislatura) | `$lookup`, `$group` |
| `GET /estatisticas/frentes-mais-numerosas` | Frentes com mais integrantes | `$project` com `$size`, `$sort`, `$limit` |

> As despesas cobrem janeiro a novembro de 2026. Agregações financeiras aceitam `ano` (padrão 2026); ranking de deputados, fornecedores e frentes aceitam `limite` (padrão 10). O partido vem do gabinete da base, não de um histórico de filiações. As quantidades de notas contam registros, inclusive desdobramentos da mesma nota. Fornecedores sem CPF/CNPJ não entram no ranking. Bancadas consideram os 648 gabinetes da 57ª legislatura, inclusive suplência.

---

## 9. Cobertura do enunciado

| Exigência do PDF | Onde está |
| :--- | :--- |
| Fonte de dados aberta e citada | Seção 2 |
| Pelo menos 5 coleções com 8 atributos | Seção 5; `ocupacoes` tem oito atributos além do `_id` |
| Relacionamentos 1:1, 1:N e N:N com justificativa | Seção 5 |
| Conexão com PyMongo e importação dos dados | `app/database.py`, `scripts/importar_dados.py` |
| `insert_*`, `update_*`, `delete_*`, `find`, `find_one` | `importar_dados.py` usa `bulk_write`; métodos diretos em `scripts/demo_crud.py`, com resultado em `relatorios/demo_crud.json` |
| Índice que otimize uma consulta | Seções 5 e 10; `relatorios/explain_indices.json` |
| `GET` de listagem e de registro específico | Seção 8 |
| `POST`, `PUT/PATCH` | **Pendente de confirmação do professor** |
| Consulta por intervalo de datas | `/despesas` e `/deputados/{id}/despesas` |
| `$gte`, `$lte`, `$ne`, `$in` | Filtros de `/deputados`, `/gabinetes`, `/despesas` |
| `$gt`, `$lt` | Consulta por faixa estrita em `scripts/demo_crud.py` |
| `$and`, `$or`, `$regex` | `/deputados`, `/despesas`, `/ocupacoes`, `/frentes` |
| `sort`, `limit`, `skip` | Todas as listagens |
| `aggregate` com `$match`, `$group`, `$sort`, `$project` | `/estatisticas/*` |
| `$lookup` | `/deputados/{id}`, `/frentes/{id}`, ranking de despesas, gastos por partido e bancadas por gênero |
| Modelos Pydantic e códigos HTTP | `app/schemas.py`, tratamento de erros em `app/main.py` |
| Logging e tratamento de exceções | `app/logging_config.py` e `app/main.py` |
| Análises e gráficos | Seção 11; quatro PNGs e relatório HTML gerados |
| Documentação e execução dos endpoints | Swagger do FastAPI, OpenAPI validado e 22 requisições HTTP; inspeção visual do navegador não realizada |
| Apresentação em sala | Roteiro da seção 13; datas a definir pela turma |

---

## 10. Exemplos de consultas e resultados

Requisições executadas na base completa em **10/12/2026**, todas com HTTP 200. Os recortes das respostas reais estão identificados. Os mesmos exemplos estão em [exemplos_consultas.json](relatorios/exemplos_consultas.json). Nas listagens, `count_documents` usa o mesmo filtro para calcular `total`.

### 1. Intervalo de datas e faixa de valor

```http
GET /despesas?data_inicio=2026-01-01&data_fim=2026-01-31&valor_min=1000&ordenar_por=valorLiquido&ordem=desc&tamanho=3
```

Consulta MongoDB:

```javascript
db.despesas.find({$and: [{valorLiquido: {$gte: 1000}},
  {dataDocumento: {$gte: ISODate("2026-01-01T00:00:00Z"),
                    $lte: ISODate("2026-01-31T23:59:59.999Z")}}]})
  .sort({valorLiquido: -1}).skip(0).limit(3)
```

Resposta real:

```json
{
  "total": 1665,
  "pagina": 1,
  "tamanho": 3,
  "total_paginas": 555,
  "itens": [
    {
      "_id": "desp_e3c94325481aa16b",
      "id_deputado": "74356",
      "ano": 2026,
      "mes": 1,
      "tipoDespesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "nomeFornecedor": "VG APOIO ADMINISTRATIVO LTDA",
      "cnpjCpfFornecedor": "411.905.200/0019-1",
      "valorDocumento": 45000.0,
      "valorLiquido": 45000.0,
      "dataDocumento": "2026-01-14T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/documentos/publ/1286/2026/8039072.pdf"
    },
    {
      "_id": "desp_4031d4f6b0bea07e",
      "id_deputado": "123756",
      "ano": 2026,
      "mes": 1,
      "tipoDespesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "nomeFornecedor": "JERSON OLIVEIRA DA SILVA",
      "cnpjCpfFornecedor": "411.733.390/0017-7",
      "valorDocumento": 42000.0,
      "valorLiquido": 42000.0,
      "dataDocumento": "2026-01-07T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/documentos/publ/2258/2026/8037539.pdf"
    },
    {
      "_id": "desp_900960d659b2130f",
      "id_deputado": "160610",
      "ano": 2026,
      "mes": 1,
      "tipoDespesa": "DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.",
      "nomeFornecedor": "XCOLORUM GRAFICA & COMUNICAÇÃO VISUAL LTDA",
      "cnpjCpfFornecedor": "261.308.880/0017-0",
      "valorDocumento": 35400.0,
      "valorLiquido": 35400.0,
      "dataDocumento": "2026-01-10T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/documentos/publ/2265/2026/8038401.pdf"
    }
  ]
}
```

### 2. Busca por fornecedor

```http
GET /despesas?fornecedor=PANTANAL&tamanho=2&ordenar_por=valorLiquido&ordem=desc
```

Consulta MongoDB:

```javascript
db.despesas.find({nomeFornecedor: {$regex: "PANTANAL", $options: "i"}})
  .sort({valorLiquido: -1}).skip(0).limit(2)
```

Resposta real:

```json
{
  "total": 649,
  "pagina": 1,
  "tamanho": 2,
  "total_paginas": 325,
  "itens": [
    {
      "_id": "desp_a50ef045015ac0ca",
      "id_deputado": "220625",
      "ano": 2026,
      "mes": 5,
      "tipoDespesa": "LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES",
      "nomeFornecedor": "PANTANAL VEÍCULOS LTDA",
      "cnpjCpfFornecedor": "073.193.230/0019-1",
      "valorDocumento": 12800.0,
      "valorLiquido": 12800.0,
      "dataDocumento": "2026-06-02T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/documentos/publ/3689/2026/8111272.pdf"
    },
    {
      "_id": "desp_1ba0adcbc44f369d",
      "id_deputado": "220625",
      "ano": 2026,
      "mes": 4,
      "tipoDespesa": "LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES",
      "nomeFornecedor": "PANTANAL VEÍCULOS LTDA",
      "cnpjCpfFornecedor": "073.193.230/0019-1",
      "valorDocumento": 12800.0,
      "valorLiquido": 12800.0,
      "dataDocumento": "2026-05-12T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/documentos/publ/3689/2026/8102385.pdf"
    }
  ]
}
```

### 3. Perfil com quatro relacionamentos

```http
GET /deputados/160541?limite_despesas=1
```

Consulta MongoDB:

```javascript
db.deputados.aggregate([
  {
    "$match": {
      "id_deputado": "160541"
    }
  },
  {
    "$lookup": {
      "from": "gabinetes",
      "localField": "id_deputado",
      "foreignField": "id_deputado",
      "as": "gabinete_lista"
    }
  },
  {
    "$lookup": {
      "from": "ocupacoes",
      "let": {
        "dep_id": "$id_deputado"
      },
      "pipeline": [
        {
          "$match": {
            "$expr": {
              "$eq": [
                "$id_deputado",
                "$$dep_id"
              ]
            }
          }
        },
        {
          "$sort": {
            "anoInicio": -1
          }
        }
      ],
      "as": "ocupacoes"
    }
  },
  {
    "$lookup": {
      "from": "frentes",
      "let": {
        "dep_id": "$id_deputado"
      },
      "pipeline": [
        {
          "$match": {
            "$expr": {
              "$in": [
                "$$dep_id",
                "$deputados_ids"
              ]
            }
          }
        },
        {
          "$sort": {
            "idLegislatura": -1,
            "titulo": 1
          }
        }
      ],
      "as": "frentes"
    }
  },
  {
    "$lookup": {
      "from": "despesas",
      "let": {
        "dep_id": "$id_deputado"
      },
      "pipeline": [
        {
          "$match": {
            "$expr": {
              "$eq": [
                "$id_deputado",
                "$$dep_id"
              ]
            }
          }
        },
        {
          "$sort": {
            "ano": -1,
            "mes": -1,
            "dataDocumento": -1
          }
        },
        {
          "$limit": 1
        }
      ],
      "as": "despesas"
    }
  },
  {
    "$addFields": {
      "gabinete": {
        "$arrayElemAt": [
          "$gabinete_lista",
          0
        ]
      }
    }
  },
  {
    "$project": {
      "gabinete_lista": 0
    }
  }
])
```

Trecho da resposta real (campos/itens selecionados):

```json
{
  "id_deputado": "160541",
  "nome": "Arthur Lira",
  "gabinete": {
    "_id": "gab_160541",
    "id_deputado": "160541",
    "nome": "17",
    "predio": "x",
    "siglaPartido": "PP",
    "siglaUf": "AL",
    "sala": "17",
    "andar": null,
    "telefone": "3215-5969",
    "email": "dep.arthurlira@camara.leg.br",
    "situacao": "Exercício"
  },
  "ocupacoes": [
    {
      "_id": "ocup_160541_10a8b698e539f488",
      "id_deputado": "160541",
      "uri": "https://dadosabertos.camara.leg.br/api/v2/deputados/160541",
      "titulo": null,
      "entidade": null,
      "entidadeUF": null,
      "entidadePais": null,
      "anoInicio": null,
      "anoFim": null
    }
  ],
  "despesas": [
    {
      "_id": "desp_6328cd1cb52a8871",
      "id_deputado": "160541",
      "ano": 2026,
      "mes": 10,
      "tipoDespesa": "COMBUSTÍVEIS E LUBRIFICANTES.",
      "nomeFornecedor": "AUTO POSTO GOLDEN GAS LAGO LTDA.",
      "cnpjCpfFornecedor": "308.792.610/0019-4",
      "valorDocumento": 200.0,
      "valorLiquido": 200.0,
      "dataDocumento": "2026-10-30T00:00:00",
      "urlDocumento": "https://www.camara.leg.br/cota-parlamentar/nota-fiscal-eletronica?ideDocumentoFiscal=8174703"
    }
  ]
}
```

### 4. Frente com membros (N:N)

```http
GET /frentes/54152
```

Consulta MongoDB:

```javascript
db.frentes.aggregate([
  {
    "$match": {
      "id_frente": "54152"
    }
  },
  {
    "$lookup": {
      "from": "deputados",
      "localField": "deputados_ids",
      "foreignField": "id_deputado",
      "as": "membros"
    }
  }
])
```

Trecho da resposta real (campos/itens selecionados):

```json
{
  "id_frente": "54152",
  "titulo": "Frente Parlamentar Mista em Defesa de Furnas",
  "idLegislatura": 56,
  "coordenador": {
    "id_deputado": "160588",
    "nome": "Diego Andrade",
    "siglaPartido": "PSD",
    "siglaUf": "MG"
  },
  "membros": [
    {
      "id_deputado": "68720",
      "nome": "Fábio Henrique"
    },
    {
      "id_deputado": "74400",
      "nome": "Paulo Pimenta"
    },
    {
      "id_deputado": "204506",
      "nome": "Marcos Pereira"
    }
  ]
}
```

### 5. Ranking de gastos

```http
GET /estatisticas/ranking-despesas?ano=2026&limite=3
```

Consulta MongoDB:

```javascript
db.despesas.aggregate([
  {
    "$match": {
      "ano": 2026
    }
  },
  {
    "$group": {
      "_id": "$id_deputado",
      "total_gasto": {
        "$sum": "$valorLiquido"
      },
      "quantidade_notas": {
        "$sum": 1
      },
      "ticket_medio": {
        "$avg": "$valorLiquido"
      }
    }
  },
  {
    "$sort": {
      "total_gasto": -1,
      "_id": 1
    }
  },
  {
    "$limit": 3
  },
  {
    "$lookup": {
      "from": "deputados",
      "localField": "_id",
      "foreignField": "id_deputado",
      "as": "deputado"
    }
  },
  {
    "$lookup": {
      "from": "gabinetes",
      "localField": "_id",
      "foreignField": "id_deputado",
      "as": "gabinete"
    }
  },
  {
    "$project": {
      "_id": 0,
      "id_deputado": "$_id",
      "nome": {
        "$arrayElemAt": [
          "$deputado.nome",
          0
        ]
      },
      "partido": {
        "$arrayElemAt": [
          "$gabinete.siglaPartido",
          0
        ]
      },
      "uf": {
        "$arrayElemAt": [
          "$gabinete.siglaUf",
          0
        ]
      },
      "total_gasto": {
        "$round": [
          "$total_gasto",
          2
        ]
      },
      "quantidade_notas": 1,
      "ticket_medio": {
        "$round": [
          "$ticket_medio",
          2
        ]
      }
    }
  }
])
```

Resposta real:

```json
[
  {
    "id_deputado": "224117",
    "nome": "Gabriel Mota",
    "partido": "UNIÃO",
    "uf": "RR",
    "total_gasto": 643564.57,
    "quantidade_notas": 51,
    "ticket_medio": 12618.91
  },
  {
    "id_deputado": "220544",
    "nome": "Antonio Andrade",
    "partido": "PSDB",
    "uf": "TO",
    "total_gasto": 607253.99,
    "quantidade_notas": 237,
    "ticket_medio": 2562.25
  },
  {
    "id_deputado": "74454",
    "nome": "Eunício Oliveira",
    "partido": "MDB",
    "uf": "CE",
    "total_gasto": 586795.32,
    "quantidade_notas": 31,
    "ticket_medio": 18928.88
  }
]
```

### 6. Gastos por partido

```http
GET /estatisticas/despesas-por-partido?ano=2026
```

Consulta MongoDB:

```javascript
db.despesas.aggregate([
  {
    "$match": {
      "ano": 2026
    }
  },
  {
    "$group": {
      "_id": "$id_deputado",
      "total_gasto": {
        "$sum": "$valorLiquido"
      },
      "notas": {
        "$sum": 1
      }
    }
  },
  {
    "$lookup": {
      "from": "gabinetes",
      "localField": "_id",
      "foreignField": "id_deputado",
      "as": "gabinete"
    }
  },
  {
    "$unwind": {
      "path": "$gabinete",
      "preserveNullAndEmptyArrays": true
    }
  },
  {
    "$group": {
      "_id": {
        "$ifNull": [
          "$gabinete.siglaPartido",
          "NÃO INFORMADO"
        ]
      },
      "total_gasto": {
        "$sum": "$total_gasto"
      },
      "quantidade_notas": {
        "$sum": "$notas"
      },
      "deputados_com_despesa": {
        "$sum": 1
      }
    }
  },
  {
    "$sort": {
      "total_gasto": -1,
      "_id": 1
    }
  },
  {
    "$project": {
      "_id": 0,
      "partido": "$_id",
      "total_gasto": {
        "$round": [
          "$total_gasto",
          2
        ]
      },
      "quantidade_notas": 1,
      "deputados_com_despesa": 1,
      "media_por_deputado": {
        "$round": [
          {
            "$divide": [
              "$total_gasto",
              "$deputados_com_despesa"
            ]
          },
          2
        ]
      }
    }
  }
])
```

Trecho da resposta real (campos/itens selecionados):

```json
[
  {
    "partido": "PL",
    "total_gasto": 29161437.1,
    "quantidade_notas": 25804,
    "deputados_com_despesa": 101,
    "media_por_deputado": 288727.1
  },
  {
    "partido": "PT",
    "total_gasto": 22344543.16,
    "quantidade_notas": 23397,
    "deputados_com_despesa": 71,
    "media_por_deputado": 314711.88
  },
  {
    "partido": "UNIÃO",
    "total_gasto": 18130505.86,
    "quantidade_notas": 12025,
    "deputados_com_despesa": 56,
    "media_por_deputado": 323759.03
  }
]
```

### 7. Evidência do índice por data

`python -m scripts.explain_indices` copiou **130.548** despesas para uma coleção temporária, consultou janeiro de 2026, criou o índice `dataDocumento_1` e repetiu a consulta com `executionStats`. A cópia foi removida ao terminar; os índices da coleção original foram preservados.

| Medida | Sem índice | Com índice |
| :--- | ---: | ---: |
| Plano | `COLLSCAN` | `FETCH` + `IXSCAN` |
| Documentos retornados | 8266 | 8266 |
| Documentos examinados | 130548 | 8266 |
| Chaves examinadas | 0 | 8266 |
| Tempo observado (ms) | 143 | 34 |

O resultado foi preservado, com aproximadamente **93,7% menos documentos examinados**. Os tempos são de uma execução e variam com o ambiente. Os planos completos estão em [explain_indices.json](relatorios/explain_indices.json).

---

## 11. Análises e visualizações

```bash
python -m scripts.gerar_relatorio --ano 2026 --limite 10
```

Abrir [relatorios/relatorio.html](relatorios/relatorio.html) em um navegador. O relatório funciona com os arquivos locais, sem servidor, e traz a leitura de cada gráfico:

| Arquivo | Análise |
| :--- | :--- |
| [despesas_por_mes.png](relatorios/despesas_por_mes.png) | Valor bruto e líquido por competência, de janeiro a novembro |
| [despesas_por_partido.png](relatorios/despesas_por_partido.png) | Maiores totais de gasto líquido por partido do gabinete |
| [top_fornecedores.png](relatorios/top_fornecedores.png) | Fornecedores agrupados por CPF/CNPJ |
| [bancadas_por_genero.png](relatorios/bancadas_por_genero.png) | Distribuição de `siglaSexo` nos gabinetes, inclusive suplência |

[dados_relatorio.json](relatorios/dados_relatorio.json) preserva os dados das agregações. O programa aceita `--saida` para outro diretório e gera gráficos com aviso quando não há despesas no período. Os quatro PNGs foram inspecionados visualmente. Textos da base são escapados no HTML.

O CRUD pode ser repetido com `python -m scripts.demo_crud`. A evidência em [demo_crud.json](relatorios/demo_crud.json) registra inserções, buscas, atualizações e exclusões, com zero registros restantes e remoção da coleção temporária.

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
- Na API, consultas ao MongoDB ficam em `app/consultas_*.py`; os routers chamam essas funções. `/health` faz ping e contagens de diagnóstico. Scripts de ETL e demonstração acessam o banco separadamente.
- Cada rota nova deve aparecer e funcionar no `/docs` antes do commit.
- Antes de mexer em um arquivo que outro integrante está editando, combinar no grupo.

---

## 13. Roteiro da apresentação

| Integrante | Sequência sugerida | Demonstração |
| :--- | :--- | :--- |
| A — dados e persistência | Fonte, cinco coleções com oito ou mais atributos, referências 1:1/1:N/N:N e documentos embutidos; explicar chaves, datas, órfãos e carga idempotente | Mostrar contagens em `/health`, um documento de cada coleção e executar `scripts.demo_crud` |
| B — API e consultas | FastAPI, schemas, routers finos e consultas separadas; filtros, paginação e erros 404/422/503 | Usar `/docs` para despesas por data/valor, perfil de deputado e frente com membros; mostrar os exemplos da seção 10 |
| C — agregações e desempenho | Explicar `$group`, `$lookup`, médias, fornecedores distintos e recorte das bancadas; interpretar os quatro gráficos | Abrir `relatorios/relatorio.html`, executar `scripts.explain_indices` e comparar documentos examinados |

Antes da apresentação, iniciar MongoDB, importar os dados e subir a API conforme a seção 7. Conferir a confirmação do professor sobre o escopo GET e definir as datas com a turma. A data original da coleta permanece não documentada.
