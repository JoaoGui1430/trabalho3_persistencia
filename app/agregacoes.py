"""Pipelines de agregação sobre a coleção de voos.

Cada função devolve uma lista de estágios para db.voos.aggregate(). Os filtros são opcionais.
"""

GRUPO = {
    'voos': {'$sum': 1},
    'cancelados': {'$sum': {'$cond': [{'$eq': ['$situacao', 'CANCELADO']}, 1, 0]}},
    'atraso_medio_minutos': {'$avg': '$medidas.atraso_partida_minutos'},
    'assentos_total': {'$sum': '$numero_assentos'},
}

# Calcula, depois do $group, as medidas derivadas. Cancelados não entram na média de atraso,
# porque $avg ignora valores nulos.
METRICAS = {
    'voos': 1,
    'realizados': {'$subtract': ['$voos', '$cancelados']},
    'cancelados': 1,
    'taxa_cancelamento_pct': {'$round': [{'$multiply': [{'$divide': ['$cancelados', '$voos']}, 100]}, 2]},
    'atraso_medio_minutos': {'$round': ['$atraso_medio_minutos', 2]},
    'assentos_total': 1,
}


def _filtro(competencia: str | None) -> list[dict]:
    return [{'$match': {'competencia': competencia}}] if competencia else []


def por_empresa(competencia: str | None = None) -> list[dict]:
    return [
        *_filtro(competencia),
        {'$group': {'_id': '$empresa_icao', **GRUPO}},
        {'$lookup': {'from': 'empresas_aereas', 'localField': '_id', 'foreignField': '_id', 'as': 'empresa'}},
        {'$unwind': '$empresa'},
        {'$project': {'_id': 0, 'codigo_icao': '$_id', 'razao_social': '$empresa.razao_social', **METRICAS}},
        {'$sort': {'voos': -1, 'codigo_icao': 1}},
    ]


def por_mes() -> list[dict]:
    return [
        {'$group': {'_id': '$competencia', **GRUPO}},
        {'$project': {'_id': 0, 'competencia': '$_id', **METRICAS}},
        {'$sort': {'competencia': 1}},
    ]


def por_rota(competencia: str | None = None, limite: int = 10) -> list[dict]:
    return [
        *_filtro(competencia),
        {'$group': {'_id': {'origem_oaci': '$origem_oaci', 'destino_oaci': '$destino_oaci'}, **GRUPO}},
        {'$sort': {'voos': -1, '_id.origem_oaci': 1, '_id.destino_oaci': 1}},
        {'$limit': limite},
        {'$lookup': {'from': 'aerodromos', 'localField': '_id.origem_oaci', 'foreignField': 'codigo_oaci', 'as': 'origem'}},
        {'$lookup': {'from': 'aerodromos', 'localField': '_id.destino_oaci', 'foreignField': 'codigo_oaci', 'as': 'destino'}},
        {'$unwind': '$origem'},
        {'$unwind': '$destino'},
        {'$project': {
            '_id': 0,
            'origem_oaci': '$_id.origem_oaci',
            'origem_nome': '$origem.nome',
            'origem_municipio': '$origem.municipio',
            'destino_oaci': '$_id.destino_oaci',
            'destino_nome': '$destino.nome',
            'destino_municipio': '$destino.municipio',
            **METRICAS,
        }},
    ]
