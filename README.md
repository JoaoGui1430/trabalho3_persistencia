# API de Aviação — Nordeste

Trabalho Prático 3 de Desenvolvimento de Software para Persistência, UFC Quixadá.
Professor: Francisco Victor da Silva Pinheiro.

A API permite explorar **64.805 registros de voos nacionais com origem ou destino no Nordeste**, de agosto a outubro de 2026. Usa FastAPI, PyMongo e MongoDB, com cinco coleções relacionadas.

Os dados são carregados a partir de arquivos CSV por um script de importação. A API disponibiliza consultas por identificador, filtros combinados, intervalos de datas, ordenação e paginação, com documentação interativa no Swagger.

## Referências de implementação

O projeto acompanha a organização da [Aula 27 — api-tse-mongodb](https://github.com/pinheirovictor/2026.2_QXD0099_persistencia/tree/main/Aula%2027%20-%2027%20de%20nov/api-tse-mongodb): `config.py`, `database.py`, `schemas.py`, routers, script de transformação e script de importação. Também foram consultados os materiais das aulas 25 e 29. O domínio, as fontes e os documentos deste trabalho são de aviação.

## Dados e modelagem

| Coleção | Documentos | Finalidade |
|---|---:|---|
| `voos` | 64.805 | Registros de voo, horários e medidas derivadas |
| `aerodromos` | 62 | Origem/destino, localização e características cadastrais |
| `pistas` | 74 | Infraestrutura dos aeródromos presentes no recorte |
| `empresas_aereas` | 8 | Cadastro dos operadores dos voos |
| `concessoes` | 19 | Contratos relacionados aos aeroportos presentes no recorte |

Total: **64.968 documentos**, com mais de oito atributos por coleção. Um voo entre dois aeroportos do Nordeste é contado uma única vez. Os aeroportos de outras regiões que se ligam ao Nordeste permanecem na base.

- [Modelagem e decisões](docs/MODELAGEM.md).
- [Schemas completos dos documentos públicos](docs/modelos_documentais.json).
- [Fontes oficiais, tamanhos e hashes dos arquivos originais](dados/aviacao/relatorios/fontes.json).
- [Dicionário dos CSVs tratados](dados/aviacao/relatorios/dicionario.csv).
- [Regras de limpeza e limitações](dados/aviacao/LEIA-ME.txt).
- [Pacote com os cinco CSVs e os relatórios de preparação](dados/aviacao/base_aviacao_nordeste_2026.zip).

Os voos vêm do [VRA da ANAC de 2026](https://siros.anac.gov.br/siros/registros/diversos/vra/2026/). As fontes complementares estão no [diretório de dados abertos da ANAC](https://sistemas.anac.gov.br/dadosabertos/). Segundo os [metadados VRA](https://www.anac.gov.br/acesso-a-informacao/dados-abertos/areas-de-atuacao/voos-e-operacoes-aereas/voo-regular-ativo-vra/62-voo-regular-ativo-vra), os horários são informados em horário de Brasília. Eles são convertidos para instantes UTC no MongoDB.

Os cadastros complementares têm datas de referência próprias. Eles contextualizam os voos e não comprovam a situação histórica de cada empresa, pista ou contrato em cada operação. Número de assentos representa capacidade, não passageiros transportados. Há 568 voos realizados sem previsão de horário; permanecem na base com atraso desconhecido. Cancelamentos também preservam as medidas desconhecidas como `null`.

## Organização

```text
app/
  config.py                 # .env e variáveis de ambiente
  database.py               # MongoClient, banco e índices
  schemas.py                # documentos, subdocumentos e respostas
  consultas.py              # paginação e validações comuns
  agregacoes.py             # pipelines de aggregate() usados nas estatísticas e nos gráficos
  main.py                   # FastAPI, middleware de log, routers e erros
  routers/
    voos.py                 # listagem, detalhe e filtros dos voos
    recursos.py             # consultas dos quatro cadastros
    cadastros.py            # CRUD e operações em lote dos cadastros
    estatisticas.py         # estatísticas por empresa, mês e rota
scripts/
  extrair_base.py           # extrai os CSVs do ZIP versionado
  aviacao_transformacao.py  # CSV -> Pydantic -> BSON
  importar_dados.py         # carga em lotes e reimportação
  baixar_dados_aviacao.py   # obtenção dos originais oficiais
  preparar_csv_aviacao.py   # limpeza e recorte
  verificar_csv_aviacao.py  # reconciliação dos CSVs com os originais
  analises.py               # gráficos com matplotlib em docs/graficos
tests/                     # testes com MongoDB real e banco temporário
docs/                      # modelagem, validação, exemplos e gráficos
dados/aviacao/
  originais/               # arquivos oficiais, somente no ambiente local
  tratados/                # cinco CSVs usados na importação, extraídos do ZIP
  relatorios/              # fontes, dicionário, ocorrências da limpeza e conferências da preparação
  base_aviacao_nordeste_2026.zip
  LEIA-ME.txt
```

## Instalação e primeira carga — PowerShell

É necessário Python 3.14 e um MongoDB em execução na porta configurada. As versões exatas usadas nos testes e os resultados estão em [docs/validacao.json](docs/validacao.json). Não é necessário Docker nem MongoDB Atlas.

Na raiz do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
.\.venv\Scripts\python.exe -m scripts.extrair_base
.\.venv\Scripts\python.exe -m scripts.importar_dados
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Copie `.env.example` apenas na primeira configuração, preservando um `.env` que já tenha sido ajustado. Para instalar somente o necessário à aplicação, use `requirements.txt`. Os comandos com o executável completo dispensam ativação do ambiente virtual e mudanças na política de execução do PowerShell.

Configuração padrão:

```dotenv
MONGODB_URI=mongodb://127.0.0.1:27017
MONGODB_DB=aviacao_nordeste
```

O importador valida os cinco arquivos e as referências antes da primeira escrita. Usa `insert_one()` para lote novo unitário, `insert_many()` para novos documentos e `bulk_write()` com `ReplaceOne` para registros já importados. Executar de novo não aumenta as contagens. A carga não apaga coleções nem registros que tenham saído de um arquivo mais novo; não é uma sincronização com exclusão. A importação pode ser retomada após falha de conexão. Não há transação única abrangendo a carga inteira.

É possível ajustar o lote: `python -m scripts.importar_dados --lote 500`. Os CSVs descompactados e os originais nacionais ficam fora do Git; o ZIP preparado é versionado para que outro integrante consiga reproduzir a carga sem baixar novamente todos os arquivos nacionais.

## Executar e consultar

- Swagger: <http://127.0.0.1:8000/docs>.
- OpenAPI: <http://127.0.0.1:8000/openapi.json>.
- Conexão: <http://127.0.0.1:8000/health>.

| Recurso | Listagem paginada | Consulta individual |
|---|---|---|
| Voos | `GET /voos` | `GET /voos/{id_voo}` |
| Aeródromos | `GET /aerodromos` | `GET /aerodromos/{id_registro}` |
| Pistas | `GET /pistas` | `GET /pistas/{id_registro}` |
| Empresas | `GET /empresas` | `GET /empresas/{id_registro}` |
| Concessões | `GET /concessoes` | `GET /concessoes/{id_registro}` |

Os cadastros (aeródromos, empresas, pistas e concessões) também aceitam `POST /{recurso}` para inserir (201), `PUT` e `PATCH /{recurso}/{id_registro}` para alterar (200) e `DELETE /{recurso}/{id_registro}` para remover (204). Também há operações em lote: `POST /{recurso}/lote` insere vários registros de uma vez, e `PATCH` e `DELETE /{recurso}/lote` alteram ou removem os registros que atendem a um filtro (aeródromos, empresas e pistas). Os dados, os códigos únicos e as referências são conferidos antes da inserção; lotes inválidos ou com conflitos detectados são recusados antes de gravar. Os voos são somente leitura, porque são dados da ANAC. Uma pista ou concessão só é criada se referenciar aeródromos existentes. A remoção de um aeródromo referenciado por voos, pistas ou concessões, ou de uma empresa que tenha voos, retorna 409. Nas empresas, `id` e `codigo_icao` devem ser iguais. Os identificadores não podem ser alterados.

Estatísticas, com `$group`, `$sort`, `$project` e `$lookup`:

- `GET /estatisticas/empresas?competencia=2026-09`: voos, cancelamentos, taxa e atraso médio por empresa.
- `GET /estatisticas/meses`: totais mensais.
- `GET /estatisticas/rotas?limite=10`: rotas mais movimentadas, com nome dos aeródromos.

Cada requisição é registrada no log com método, rota, status e tempo. Respostas de erro saem como aviso.

Exemplos de consultas com as respostas reais estão em [docs/EXEMPLOS.md](docs/EXEMPLOS.md). Para gerar os gráficos de [docs/graficos](docs/graficos):

```powershell
.\.venv\Scripts\python.exe -m scripts.analises
```

Exemplos no navegador ou Swagger:

```text
/voos?empresa=AZU&origem=SBFZ&competencia=2026-09&situacao=REALIZADO
/voos?uf=CE&data_inicio=2026-08-01&data_fim=2026-08-31
/voos?empresas=AZU&empresas=GLO&somente_atrasados=true&atraso_minimo=30&atraso_maximo=120
/voos?atraso_inferior_a=60&situacao_diferente=CANCELADO
/voos?campo_data=partida_real&data_inicio=2026-10-01&data_fim=2026-10-31
/voos?busca=FORTALEZA&ordenar_por=atraso_partida&ordem=desc&pagina=2&limite=10
/aerodromos?uf=CE&nome=Pinto
/empresas/AZU
/pistas?aerodromo_id=67&comprimento_minimo=2000&luz_borda=true
/concessoes?aeroporto=SBFZ&data_inicio=2017-01-01&data_fim=2017-12-31
/concessoes/004-anac-2017-sbfz
```

Todos os filtros fornecidos são combinados. `uf` significa origem **ou** destino na UF indicada. A busca textual é literal, com regex escapada. Códigos aceitam minúsculas; datas seguem `AAAA-MM-DD`. O último dia do intervalo é incluído por completo. Datas de horário são interpretadas em Brasília; datas sem horário, como `referencia`, usam o próprio dia civil. São aceitos anos entre 1900 e 2100.

Para listar, use `pagina` (1 a 100.000), `limite` (1 a 100) e `ordem=asc|desc`. `ordenar_por` possui valores permitidos por recurso, apresentados no Swagger. `_id` desempata ordenações para estabilizar a paginação. Em campos opcionais, a ordenação segue o MongoDB: nulos aparecem antes dos valores em ordem crescente. O número do voo é texto e pode ser alfanumérico; sozinho não identifica um registro.

A resposta contém `total`, `pagina`, `limite`, `total_paginas` e `dados`. Filtro sem correspondências retorna lista vazia com HTTP 200. Detalhe inexistente retorna 404, entrada inválida retorna 422 e falha MongoDB retorna 503. Os operadores usados incluem `$gt`, `$gte`, `$lt`, `$lte`, `$ne`, `$in`, `$and`, `$or` e `$regex`, além de `sort()`, `skip()` e `limit()`.

## Testes

Com o MongoDB em execução:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

Os testes importam a base completa em um banco `trabalho3_test_<uuid>`, conferem os resultados e removem somente esse banco temporário. O banco da aplicação não é apagado. `MONGODB_TEST_URI` permite escolher outra instância de teste. Os testes falham explicitamente se o MongoDB real não estiver disponível; não há substituição por banco em memória.

A suíte cobre carga, BSON e fusos, reimportação, arquivo inválido antes da gravação, extração, cinco listagens e detalhes, paginação estável, filtros combinados, datas, campos ausentes, busca literal, índices e erros HTTP. Consulte [o registro da validação](docs/validacao.json).
