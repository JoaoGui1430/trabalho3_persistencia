# Exemplos de consultas e resultados

Respostas reais da API em `127.0.0.1:8000`, geradas em 2026-12-10 contra a base completa. Listas longas aparecem abreviadas, com a indicação dos itens omitidos. A documentação interativa está em `/docs`.

Os exemplos de escrita (POST, PATCH e DELETE) foram executados em sequência e limpos ao final: a empresa `ZZT` é criada, alterada e removida.

### Filtros combinados em voos

Combina `$and` com igualdade, `$regex` (código) e intervalo de competência.

```http
GET /voos?empresa=AZU&origem=SBFZ&competencia=2026-09&situacao=REALIZADO&limite=2
```

Status: **200**

```json
{
  "total": 328,
  "pagina": 1,
  "limite": 2,
  "total_paginas": 164,
  "dados": [
    {
      "id": "53991b975c11e463c564e21a",
      "empresa_icao": "AZU",
      "empresa_nome_vra": "AZUL LINHAS AÉREAS BRASILEIRAS S/A",
      "numero_voo": "Z9803",
      "codigo_di": "6",
      "tipo_linha": "N",
      "modelo_equipamento": "E295",
      "numero_assentos": 0,
      "origem_oaci": "SBFZ",
      "destino_oaci": "SBKP",
      "origem_id": "67",
      "destino_id": "240",
      "origem_uf": "CE",
      "destino_uf": "SP",
      "origem_descricao": "PINTO MARTINS - FORTALEZA - CE - BRASIL",
      "destino_descricao": "VIRACOPOS - CAMPINAS - SP - BRASIL",
      "horarios": {
        "partida_prevista": null,
        "partida_real": "2026-09-11T11:27:00Z",
        "chegada_prevista": null,
        "chegada_real": "2026-09-11T14:48:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-09-11",
      "competencia": "2026-09",
      "situacao_partida_fonte": null,
      "situacao_chegada_fonte": null,
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": null,
        "desvio_chegada_minutos": null,
        "atraso_partida_minutos": null,
        "atraso_chegada_minutos": null,
        "duracao_real_minutos": 201,
        "desvio_maior_24h": false
      }
    },
    {
      "id": "a3289278de09f9cd12dda166",
      "empresa_icao": "AZU",
      "empresa_nome_vra": "AZUL LINHAS AÉREAS BRASILEIRAS S/A",
      "numero_voo": "Z9361",
      "codigo_di": "2",
      "tipo_linha": "N",
      "modelo_equipamento": "E295",
      "numero_assentos": 136,
      "origem_oaci": "SBFZ",
      "destino_oaci": "SBCF",
      "origem_id": "67",
      "destino_id": "91",
      "origem_uf": "CE",
      "destino_uf": "MG",
      "origem_descricao": "PINTO MARTINS - FORTALEZA - CE - BRASIL",
      "destino_descricao": "TANCREDO NEVES - CONFINS - MG - BRASIL",
      "horarios": {
        "partida_prevista": null,
        "partida_real": "2026-09-27T19:34:00Z",
        "chegada_prevista": null,
        "chegada_real": "2026-09-27T22:19:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-09-27",
      "competencia": "2026-09",
      "situacao_partida_fonte": null,
      "situacao_chegada_fonte": null,
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": null,
        "desvio_chegada_minutos": null,
        "atraso_partida_minutos": null,
        "atraso_chegada_minutos": null,
        "duracao_real_minutos": 165,
        "desvio_maior_24h": false
      }
    }
  ]
}
```

### Lista de empresas com `$in` e atraso entre 30 e 120 minutos

Usa `$in` para as empresas, `$gt` para atraso positivo e `$gte`/`$lte` para o intervalo.

```http
GET /voos?empresas=AZU&empresas=GLO&somente_atrasados=true&atraso_minimo=30&atraso_maximo=120&limite=2
```

Status: **200**

```json
{
  "total": 2822,
  "pagina": 1,
  "limite": 2,
  "total_paginas": 1411,
  "dados": [
    {
      "id": "3b424eb6ff637b4e234eb8b1",
      "empresa_icao": "GLO",
      "empresa_nome_vra": "GOL LINHAS AÉREAS S.A. (EX- VRG LINHAS AÉREAS S.A.)",
      "numero_voo": "1549",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "B38M",
      "numero_assentos": 186,
      "origem_oaci": "SBSG",
      "destino_oaci": "SBSP",
      "origem_id": "206",
      "destino_id": "239",
      "origem_uf": "RN",
      "destino_uf": "SP",
      "origem_descricao": "GOVERNADOR ALUIZIO ALVES - SÃO GONÇALO DO AMARANTE - RN - BRASIL",
      "destino_descricao": "CONGONHAS - SÃO PAULO - SP - BRASIL",
      "horarios": {
        "partida_prevista": "2026-08-01T07:50:00Z",
        "partida_real": "2026-08-01T08:37:00Z",
        "chegada_prevista": "2026-08-01T11:20:00Z",
        "chegada_real": "2026-08-01T12:09:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-08-01",
      "competencia": "2026-08",
      "situacao_partida_fonte": "Atraso 30-60",
      "situacao_chegada_fonte": "Atraso 30-60",
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": 47,
        "desvio_chegada_minutos": 49,
        "atraso_partida_minutos": 47,
        "atraso_chegada_minutos": 49,
        "duracao_real_minutos": 212,
        "desvio_maior_24h": false
      }
    },
    {
      "id": "b2021ffd3fc3994afa98b82e",
      "empresa_icao": "GLO",
      "empresa_nome_vra": "GOL LINHAS AÉREAS S.A. (EX- VRG LINHAS AÉREAS S.A.)",
      "numero_voo": "1676",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "B738",
      "numero_assentos": 175,
      "origem_oaci": "SBGR",
      "destino_oaci": "SBSG",
      "origem_id": "541",
      "destino_id": "206",
      "origem_uf": "SP",
      "destino_uf": "RN",
      "origem_descricao": "GUARULHOS - GOVERNADOR ANDRÉ FRANCO MONTORO - GUARULHOS - SP - BRASIL",
      "destino_descricao": "GOVERNADOR ALUIZIO ALVES - SÃO GONÇALO DO AMARANTE - RN - BRASIL",
      "horarios": {
        "partida_prevista": "2026-08-01T11:55:00Z",
        "partida_real": "2026-08-01T12:29:00Z",
        "chegada_prevista": "2026-08-01T15:20:00Z",
        "chegada_real": "2026-08-01T15:56:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-08-01",
      "competencia": "2026-08",
      "situacao_partida_fonte": "Atraso 30-60",
      "situacao_chegada_fonte": "Atraso 30-60",
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": 34,
        "desvio_chegada_minutos": 36,
        "atraso_partida_minutos": 34,
        "atraso_chegada_minutos": 36,
        "duracao_real_minutos": 207,
        "desvio_maior_24h": false
      }
    }
  ]
}
```

### Operadores `$lt` e `$ne`

Voos com atraso inferior a 60 minutos e situação diferente de CANCELADO.

```http
GET /voos?atraso_inferior_a=60&situacao_diferente=CANCELADO&limite=2
```

Status: **200**

```json
{
  "total": 61556,
  "pagina": 1,
  "limite": 2,
  "total_paginas": 30778,
  "dados": [
    {
      "id": "d32d4d812439f0f7f04b63ae",
      "empresa_icao": "TAM",
      "empresa_nome_vra": "TAM LINHAS AÉREAS S.A.",
      "numero_voo": "3234",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "A321",
      "numero_assentos": 224,
      "origem_oaci": "SBGR",
      "destino_oaci": "SBAR",
      "origem_id": "541",
      "destino_id": "540",
      "origem_uf": "SP",
      "destino_uf": "SE",
      "origem_descricao": "GUARULHOS - GOVERNADOR ANDRÉ FRANCO MONTORO - GUARULHOS - SP - BRASIL",
      "destino_descricao": "SANTA MARIA - ARACAJU - SE - BRASIL",
      "horarios": {
        "partida_prevista": "2026-08-01T03:05:00Z",
        "partida_real": "2026-08-01T03:26:00Z",
        "chegada_prevista": "2026-08-01T05:40:00Z",
        "chegada_real": "2026-08-01T06:05:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-08-01",
      "competencia": "2026-08",
      "situacao_partida_fonte": "Pontual",
      "situacao_chegada_fonte": "Pontual",
      "codeshare": "ARG/8053, QTR/5115, DAL/6113",
      "medidas": {
        "desvio_partida_minutos": 21,
        "desvio_chegada_minutos": 25,
        "atraso_partida_minutos": 21,
        "atraso_chegada_minutos": 25,
        "duracao_real_minutos": 159,
        "desvio_maior_24h": false
      }
    },
    {
      "id": "ee838b8318dd47bfa9c4edf4",
      "empresa_icao": "TAM",
      "empresa_nome_vra": "TAM LINHAS AÉREAS S.A.",
      "numero_voo": "3434",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "A320",
      "numero_assentos": 180,
      "origem_oaci": "SBGR",
      "destino_oaci": "SBIZ",
      "origem_id": "541",
      "destino_id": "87",
      "origem_uf": "SP",
      "destino_uf": "MA",
      "origem_descricao": "GUARULHOS - GOVERNADOR ANDRÉ FRANCO MONTORO - GUARULHOS - SP - BRASIL",
      "destino_descricao": "PREFEITO RENATO MOREIRA - IMPERATRIZ - MA - BRASIL",
      "horarios": {
        "partida_prevista": "2026-08-01T03:05:00Z",
        "partida_real": "2026-08-01T03:25:00Z",
        "chegada_prevista": "2026-08-01T06:00:00Z",
        "chegada_real": "2026-08-01T06:08:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-08-01",
      "competencia": "2026-08",
      "situacao_partida_fonte": "Pontual",
      "situacao_chegada_fonte": "Pontual",
      "codeshare": "ARG/8151, QTR/5137",
      "medidas": {
        "desvio_partida_minutos": 20,
        "desvio_chegada_minutos": 8,
        "atraso_partida_minutos": 20,
        "atraso_chegada_minutos": 8,
        "duracao_real_minutos": 163,
        "desvio_maior_24h": false
      }
    }
  ]
}
```

### Intervalo de datas com horário de Brasília

Voos com partida real em outubro de 2026, incluindo o último dia.

```http
GET /voos?campo_data=partida_real&data_inicio=2026-10-01&data_fim=2026-10-31&limite=2
```

Status: **200**

```json
{
  "total": 21314,
  "pagina": 1,
  "limite": 2,
  "total_paginas": 10657,
  "dados": [
    {
      "id": "0011171c01f530126c06ef04",
      "empresa_icao": "AZU",
      "empresa_nome_vra": "AZUL LINHAS AÉREAS BRASILEIRAS S/A",
      "numero_voo": "Z2359",
      "codigo_di": "3",
      "tipo_linha": "N",
      "modelo_equipamento": "A20N",
      "numero_assentos": 174,
      "origem_oaci": "SBMO",
      "destino_oaci": "SBMO",
      "origem_id": "284",
      "destino_id": "284",
      "origem_uf": "AL",
      "destino_uf": "AL",
      "origem_descricao": "ZUMBI DOS PALMARES - RIO LARGO - AL - BRASIL",
      "destino_descricao": "ZUMBI DOS PALMARES - RIO LARGO - AL - BRASIL",
      "horarios": {
        "partida_prevista": null,
        "partida_real": "2026-10-13T14:46:00Z",
        "chegada_prevista": null,
        "chegada_real": "2026-10-13T15:01:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-10-13",
      "competencia": "2026-10",
      "situacao_partida_fonte": null,
      "situacao_chegada_fonte": null,
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": null,
        "desvio_chegada_minutos": null,
        "atraso_partida_minutos": null,
        "atraso_chegada_minutos": null,
        "duracao_real_minutos": 15,
        "desvio_maior_24h": false
      }
    },
    {
      "id": "028af9157929c161c68af248",
      "empresa_icao": "AZU",
      "empresa_nome_vra": "AZUL LINHAS AÉREAS BRASILEIRAS S/A",
      "numero_voo": "Z2562",
      "codigo_di": "4",
      "tipo_linha": "N",
      "modelo_equipamento": "A20N",
      "numero_assentos": 174,
      "origem_oaci": "SBSG",
      "destino_oaci": "SBVT",
      "origem_id": "206",
      "destino_id": "72",
      "origem_uf": "RN",
      "destino_uf": "ES",
      "origem_descricao": "GOVERNADOR ALUIZIO ALVES - SÃO GONÇALO DO AMARANTE - RN - BRASIL",
      "destino_descricao": "EURICO DE AGUIAR SALLES - VITÓRIA - ES - BRASIL",
      "horarios": {
        "partida_prevista": null,
        "partida_real": "2026-10-02T14:21:00Z",
        "chegada_prevista": null,
        "chegada_real": "2026-10-02T17:53:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-10-02",
      "competencia": "2026-10",
      "situacao_partida_fonte": null,
      "situacao_chegada_fonte": null,
      "codeshare": null,
      "medidas": {
        "desvio_partida_minutos": null,
        "desvio_chegada_minutos": null,
        "atraso_partida_minutos": null,
        "atraso_chegada_minutos": null,
        "duracao_real_minutos": 212,
        "desvio_maior_24h": false
      }
    }
  ]
}
```

### Busca textual literal com ordenação e paginação

Busca `FORTALEZA` como texto literal (regex escapada), ordena por atraso decrescente e pede a página 2.

```http
GET /voos?busca=FORTALEZA&ordenar_por=atraso_partida&ordem=desc&pagina=2&limite=2
```

Status: **200**

```json
{
  "total": 9822,
  "pagina": 2,
  "limite": 2,
  "total_paginas": 4911,
  "dados": [
    {
      "id": "5e95d2d474d2eae92c22608f",
      "empresa_icao": "GLO",
      "empresa_nome_vra": "GOL LINHAS AÉREAS S.A. (EX- VRG LINHAS AÉREAS S.A.)",
      "numero_voo": "1557",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "B738",
      "numero_assentos": 175,
      "origem_oaci": "SBFZ",
      "destino_oaci": "SBGR",
      "origem_id": "67",
      "destino_id": "541",
      "origem_uf": "CE",
      "destino_uf": "SP",
      "origem_descricao": "PINTO MARTINS - FORTALEZA - CE - BRASIL",
      "destino_descricao": "GUARULHOS - GOVERNADOR ANDRÉ FRANCO MONTORO - GUARULHOS - SP - BRASIL",
      "horarios": {
        "partida_prevista": "2026-10-22T21:20:00Z",
        "partida_real": "2026-10-23T04:05:00Z",
        "chegada_prevista": "2026-10-23T01:05:00Z",
        "chegada_real": "2026-10-23T07:39:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-10-22",
      "competencia": "2026-10",
      "situacao_partida_fonte": "Atraso > 240",
      "situacao_chegada_fonte": "Atraso > 240",
      "codeshare": "ARG/7673, CMP/3585, TAP/4152, AVA/4628, ETH/4119, AEA/2323, RAM/9063, UAE/3618",
      "medidas": {
        "desvio_partida_minutos": 405,
        "desvio_chegada_minutos": 394,
        "atraso_partida_minutos": 405,
        "atraso_chegada_minutos": 394,
        "duracao_real_minutos": 214,
        "desvio_maior_24h": false
      }
    },
    {
      "id": "2916c75af78972ef81ea3f14",
      "empresa_icao": "AZU",
      "empresa_nome_vra": "AZUL LINHAS AÉREAS BRASILEIRAS S/A",
      "numero_voo": "2913",
      "codigo_di": "0",
      "tipo_linha": "N",
      "modelo_equipamento": "E295",
      "numero_assentos": 136,
      "origem_oaci": "SBFZ",
      "destino_oaci": "SBRF",
      "origem_id": "67",
      "destino_id": "159",
      "origem_uf": "CE",
      "destino_uf": "PE",
      "origem_descricao": "PINTO MARTINS - FORTALEZA - CE - BRASIL",
      "destino_descricao": "GUARARAPES - GILBERTO FREYRE - RECIFE - PE - BRASIL",
      "horarios": {
        "partida_prevista": "2026-08-05T07:45:00Z",
        "partida_real": "2026-08-05T14:17:00Z",
        "chegada_prevista": "2026-08-05T09:00:00Z",
        "chegada_real": "2026-08-05T16:04:00Z"
      },
      "situacao": "REALIZADO",
      "justificativa": null,
      "referencia": "2026-08-05",
      "competencia": "2026-08",
      "situacao_partida_fonte": "Atraso > 240",
      "situacao_chegada_fonte": "Atraso > 240",
      "codeshare": "TAP/5147",
      "medidas": {
        "desvio_partida_minutos": 392,
        "desvio_chegada_minutos": 424,
        "atraso_partida_minutos": 392,
        "atraso_chegada_minutos": 424,
        "duracao_real_minutos": 107,
        "desvio_maior_24h": false
      }
    }
  ]
}
```

### Aeródromos por UF e nome

Combina filtros de igualdade e busca parcial por nome.

```http
GET /aerodromos?uf=CE&nome=Pinto
```

Status: **200**

```json
{
  "total": 1,
  "pagina": 1,
  "limite": 20,
  "total_paginas": 1,
  "dados": [
    {
      "id": "67",
      "ciad": "CE0001",
      "codigo_oaci": "SBFZ",
      "nome": "Pinto Martins",
      "municipio": "FORTALEZA",
      "uf": "CE",
      "pais": "Brasil",
      "tipo_uso": "Público",
      "situacao": "Cadastrado",
      "localizacao": {
        "latitude": -3.7758333,
        "longitude": -38.5322222,
        "altitude_m": 25.0,
        "latitude_original": "03°46'33,0\"S",
        "longitude_original": "038°31'56,0\"W"
      },
      "operacao_diurna": null,
      "operacao_noturna": null,
      "municipio_servido": "Fortaleza",
      "uf_servido": "CE",
      "classe_rbac_153": "4",
      "classe_rbac_107": "AP-2",
      "certificacao_operacional": false,
      "validade_cadastro": null,
      "restricao": null
    }
  ]
}
```

### Pistas com comparação numérica

Pistas do aeródromo 67 com comprimento mínimo e luz de borda.

```http
GET /pistas?aerodromo_id=67&comprimento_minimo=2000&luz_borda=true&limite=2
```

Status: **200**

```json
{
  "total": 1,
  "pagina": 1,
  "limite": 2,
  "total_paginas": 1,
  "dados": [
    {
      "id": "a146e638393e8087c495d80e",
      "aerodromo_id": "67",
      "pista_id": "827",
      "comprimento_m": 2755.0,
      "largura_m": 45.0,
      "resistencia": "66/F/A/X/T",
      "pavimento": "Asfalto",
      "codigo_referencia": "4E",
      "cabeceira_menor_id": "1767",
      "regra_cabeceira_menor": "13 - IFR - CAT I",
      "cabeceira_maior_id": "1768",
      "regra_cabeceira_maior": "31 - IFR Não Precisão",
      "luz_eixo_pista": false,
      "luz_borda_pista": true,
      "possui_variantes_cadastro": false
    }
  ]
}
```

### Concessões por aeroporto e período

Contratos do recorte com assinatura em 2017.

```http
GET /concessoes?aeroporto=SBFZ&data_inicio=2017-01-01&data_fim=2017-12-31
```

Status: **200**

```json
{
  "total": 1,
  "pagina": 1,
  "limite": 20,
  "total_paginas": 1,
  "dados": [
    {
      "id": "004-anac-2017-sbfz",
      "contrato": "004/ANAC/2017 - SBFZ",
      "objeto": "Fortaleza/CE",
      "codigos_iata": [
        "FOR"
      ],
      "concessionaria": "Fraport Brasil S.A. Aeroporto de Fortaleza",
      "cnpj": "27059565000109",
      "cnpj_tem_14_digitos": true,
      "data_assinatura": "2017-07-28",
      "data_eficacia": "2017-08-29",
      "prazo_anos": 30,
      "aeroportos_oaci": [
        "SBFZ"
      ],
      "aeroportos_recorte_oaci": [
        "SBFZ"
      ],
      "data_atualizacao_fonte": "2026-08-01"
    }
  ]
}
```

### Totais mensais (`$group`, `$project`, `$sort`)

Voos, cancelamentos, taxa e atraso médio por mês.

```http
GET /estatisticas/meses
```

Status: **200**

```json
[
  {
    "voos": 21908,
    "realizados": 21739,
    "cancelados": 169,
    "taxa_cancelamento_pct": 0.77,
    "atraso_medio_minutos": 7.87,
    "assentos_total": 3893993,
    "competencia": "2026-08"
  },
  {
    "voos": 21364,
    "realizados": 21057,
    "cancelados": 307,
    "taxa_cancelamento_pct": 1.44,
    "atraso_medio_minutos": 10.56,
    "assentos_total": 3797541,
    "competencia": "2026-09"
  },
  {
    "voos": 21533,
    "realizados": 21313,
    "cancelados": 220,
    "taxa_cancelamento_pct": 1.02,
    "atraso_medio_minutos": 9.44,
    "assentos_total": 3797875,
    "competencia": "2026-10"
  }
]
```

### Empresas com `$lookup` em `empresas_aereas`

Estatísticas por empresa com razão social obtida por `$lookup`.

```http
GET /estatisticas/empresas?competencia=2026-09
```

Status: **200**

```json
[
  {
    "voos": 7432,
    "realizados": 7363,
    "cancelados": 69,
    "taxa_cancelamento_pct": 0.93,
    "atraso_medio_minutos": 10.46,
    "assentos_total": 1462100,
    "codigo_icao": "TAM",
    "razao_social": "TAM LINHAS AÉREAS S.A."
  },
  {
    "voos": 6881,
    "realizados": 6757,
    "cancelados": 124,
    "taxa_cancelamento_pct": 1.8,
    "atraso_medio_minutos": 10.82,
    "assentos_total": 1098745,
    "codigo_icao": "AZU",
    "razao_social": "AZUL LINHAS AÉREAS BRASILEIRAS S/A"
  },
  {
    "voos": 6696,
    "realizados": 6625,
    "cancelados": 71,
    "taxa_cancelamento_pct": 1.06,
    "atraso_medio_minutos": 10.66,
    "assentos_total": 1232830,
    "codigo_icao": "GLO",
    "razao_social": "GOL LINHAS AÉREAS S.A. (EX- VRG LINHAS AÉREAS S.A.)"
  },
  "... 5 itens omitidos"
]
```

### Rotas com `$lookup` duplo em `aerodromos`

Rotas mais movimentadas com nome e município de origem e destino.

```http
GET /estatisticas/rotas?limite=3
```

Status: **200**

```json
[
  {
    "voos": 1405,
    "realizados": 1386,
    "cancelados": 19,
    "taxa_cancelamento_pct": 1.35,
    "atraso_medio_minutos": 13.27,
    "assentos_total": 276680,
    "origem_oaci": "SBRF",
    "origem_nome": "AEROPORTO INTERNACIONAL RECIFE/GUARARAPES - GILBERTO FREYRE",
    "origem_municipio": "RECIFE",
    "destino_oaci": "SBGR",
    "destino_nome": "Guarulhos - Governador André Franco Montoro",
    "destino_municipio": "GUARULHOS"
  },
  {
    "voos": 1393,
    "realizados": 1385,
    "cancelados": 8,
    "taxa_cancelamento_pct": 0.57,
    "atraso_medio_minutos": 13.68,
    "assentos_total": 275754,
    "origem_oaci": "SBGR",
    "origem_nome": "Guarulhos - Governador André Franco Montoro",
    "origem_municipio": "GUARULHOS",
    "destino_oaci": "SBRF",
    "destino_nome": "AEROPORTO INTERNACIONAL RECIFE/GUARARAPES - GILBERTO FREYRE",
    "destino_municipio": "RECIFE"
  },
  {
    "voos": 1313,
    "realizados": 1285,
    "cancelados": 28,
    "taxa_cancelamento_pct": 2.13,
    "atraso_medio_minutos": 7.65,
    "assentos_total": 235724,
    "origem_oaci": "SBSV",
    "origem_nome": "DEPUTADO LUÍS EDUARDO MAGALHÃES",
    "origem_municipio": "SALVADOR",
    "destino_oaci": "SBSP",
    "destino_nome": "SÃO PAULO/CONGONHAS - DEPUTADO FREITAS NOBRE",
    "destino_municipio": "SÃO PAULO"
  }
]
```

### Inserir empresa (201)

Cadastro novo, com identificador definido no corpo.

```http
POST /empresas
```

Corpo:
```json
{
  "id": "ZZT",
  "codigo_icao": "ZZT",
  "razao_social": "Empresa de exemplo",
  "estrangeira_fonte": null,
  "servicos": null,
  "endereco": null,
  "cidade": null,
  "uf": null,
  "cep": null,
  "telefone": null,
  "email": null,
  "instrumento_autorizacao": null,
  "data_instrumento": null,
  "situacao": null,
  "data_atualizacao_fonte": "2026-04-06"
}
```

Status: **201**

```json
{
  "id": "ZZT",
  "codigo_icao": "ZZT",
  "razao_social": "Empresa de exemplo",
  "estrangeira_fonte": null,
  "servicos": null,
  "endereco": null,
  "cidade": null,
  "uf": null,
  "cep": null,
  "telefone": null,
  "email": null,
  "instrumento_autorizacao": null,
  "data_instrumento": null,
  "situacao": null,
  "data_atualizacao_fonte": "2026-04-06"
}
```

### Alterar campo (200)

Atualização parcial: só o campo enviado muda; o restante é validado junto.

```http
PATCH /empresas/ZZT
```

Corpo:
```json
{
  "situacao": "ATIVA"
}
```

Status: **200**

```json
{
  "id": "ZZT",
  "codigo_icao": "ZZT",
  "razao_social": "Empresa de exemplo",
  "estrangeira_fonte": null,
  "servicos": null,
  "endereco": null,
  "cidade": null,
  "uf": null,
  "cep": null,
  "telefone": null,
  "email": null,
  "instrumento_autorizacao": null,
  "data_instrumento": null,
  "situacao": "ATIVA",
  "data_atualizacao_fonte": "2026-04-06"
}
```

### Tentar alterar identificador (422)

O código ICAO é imutável porque os voos o referenciam.

```http
PATCH /empresas/ZZT
```

Corpo:
```json
{
  "codigo_icao": "OUT"
}
```

Status: **422**

```json
{
  "detail": "O campo codigo_icao não pode ser alterado."
}
```

### Remover empresa referenciada por voos (409)

Remoção bloqueada enquanto houver voos da empresa.

```http
DELETE /empresas/AZU
```

Status: **409**

```json
{
  "detail": "Não é possível remover: há registros em voos que referenciam este cadastro."
}
```

### Inserir pista com aeródromo inexistente (422)

A referência é validada antes da gravação.

```http
POST /pistas
```

Corpo:
```json
{
  "id": "ffffffffffffffffffffffff",
  "aerodromo_id": "9999999999",
  "pista_id": "1",
  "comprimento_m": 1000,
  "largura_m": 30,
  "resistencia": null,
  "pavimento": null,
  "codigo_referencia": null,
  "cabeceira_menor_id": null,
  "regra_cabeceira_menor": null,
  "cabeceira_maior_id": null,
  "regra_cabeceira_maior": null,
  "luz_eixo_pista": null,
  "luz_borda_pista": null,
  "possui_variantes_cadastro": false
}
```

Status: **422**

```json
{
  "detail": "aerodromo_id sem cadastro correspondente: 9999999999."
}
```

### Remover empresa de exemplo (204)

Sem referências, a remoção é aceita. A resposta não tem corpo.

```http
DELETE /empresas/ZZT
```

Status: **204**

```json
(sem corpo)
```

### Detalhe inexistente (404)

Identificador bem formado que não existe na base.

```http
GET /voos/000000000000000000000000
```

Status: **404**

```json
{
  "detail": "Registro não encontrado."
}
```

### Parâmetro inválido (422)

Página zero é rejeitada pela validação.

```http
GET /voos?pagina=0
```

Status: **422**

```json
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": [
        "query",
        "pagina"
      ],
      "msg": "Input should be greater than or equal to 1",
      "input": "0",
      "ctx": {
        "ge": 1
      }
    }
  ]
}
```
