from functools import lru_cache

from pymongo import ASCENDING, MongoClient
from pymongo.database import Database

from app.config import mongo_db_name, mongo_uri

COLECOES = ('aerodromos', 'empresas_aereas', 'pistas', 'concessoes', 'voos')


@lru_cache(maxsize=1)
def get_client() -> MongoClient:
    return MongoClient(mongo_uri(), serverSelectionTimeoutMS=4000, connectTimeoutMS=4000,
                       socketTimeoutMS=15000, tz_aware=True, appname='trabalho3-aviacao')


def get_db() -> Database:
    return get_client()[mongo_db_name()]


def criar_indices(db: Database) -> None:

    db.aerodromos.create_index('codigo_oaci', unique=True)
    db.aerodromos.create_index([('uf', ASCENDING), ('nome', ASCENDING), ('_id', ASCENDING)])
    db.empresas_aereas.create_index('codigo_icao', unique=True)
    db.pistas.create_index([('aerodromo_id', ASCENDING), ('comprimento_m', ASCENDING), ('_id', ASCENDING)])
    db.concessoes.create_index('aeroportos_recorte_oaci')
    db.voos.create_index([('horarios.partida_prevista', ASCENDING), ('_id', ASCENDING)])
    db.voos.create_index([('empresa_icao', ASCENDING), ('horarios.partida_prevista', ASCENDING), ('_id', ASCENDING)])
    db.voos.create_index([('origem_oaci', ASCENDING), ('destino_oaci', ASCENDING), ('horarios.partida_prevista', ASCENDING), ('_id', ASCENDING)])
    db.voos.create_index([('competencia', ASCENDING), ('_id', ASCENDING)])
