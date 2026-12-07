import argparse
import logging
from pathlib import Path

from pymongo import ReplaceOne
from pymongo.database import Database

from app.config import ROOT
from app.database import COLECOES, criar_indices, get_db
from scripts.aviacao_transformacao import ler_documentos

logger = logging.getLogger('importar_aviacao')
PASTA_DADOS = ROOT / 'dados/aviacao/tratados'


def validar_base(pasta: Path) -> dict[str, list[dict]]:
    base = {}
    for nome in COLECOES:
        arquivo = pasta / f'{nome}.csv'
        documentos = list(ler_documentos(nome, arquivo))
        if not documentos:
            raise ValueError(f'Coleção vazia: {nome}')
        if len({d['_id'] for d in documentos}) != len(documentos):
            raise ValueError(f'Identificadores duplicados: {nome}')
        base[nome] = documentos
    aeroportos = {d['_id']: d for d in base['aerodromos']}
    empresas = {d['_id'] for d in base['empresas_aereas']}
    if any(d['_id'] != d['codigo_icao'] for d in base['empresas_aereas']):
        raise ValueError('ID de empresa deve ser igual ao seu código ICAO')
    oaci = {d['codigo_oaci'] for d in aeroportos.values()}
    if len(oaci) != len(aeroportos):
        raise ValueError('Código OACI repetido entre aeródromos')
    for voo in base['voos']:
        if voo['empresa_icao'] not in empresas:
            raise ValueError(f"Voo {voo['_id']}: empresa sem cadastro")
        for ponta in ('origem', 'destino'):
            aeroporto = aeroportos.get(voo[f'{ponta}_id'])
            if aeroporto is None or aeroporto['codigo_oaci'] != voo[f'{ponta}_oaci']:
                raise ValueError(f"Voo {voo['_id']}: {ponta} sem cadastro compatível")
    for pista in base['pistas']:
        if pista['aerodromo_id'] not in aeroportos:
            raise ValueError(f"Pista {pista['_id']}: aeródromo sem cadastro")
    for concessao in base['concessoes']:
        if not set(concessao['aeroportos_recorte_oaci']) <= oaci:
            raise ValueError(f"Concessão {concessao['_id']}: aeroporto do recorte sem cadastro")
    return base


def importar_colecao(db: Database, nome: str, documentos: list[dict], lote: int) -> dict:
    resultado = dict(colecao=nome, processados=0, inseridos=0, encontrados=0, modificados=0)
    for inicio in range(0, len(documentos), lote):
        bloco = documentos[inicio:inicio + lote]
        existentes = {d['_id'] for d in db[nome].find({'_id': {'$in': [d['_id'] for d in bloco]}}, {'_id': 1})}
        novos = [d for d in bloco if d['_id'] not in existentes]
        anteriores = [d for d in bloco if d['_id'] in existentes]
        if len(novos) == 1:
            db[nome].insert_one(novos[0])
        elif novos:
            db[nome].insert_many(novos, ordered=True)
        if anteriores:
            resposta = db[nome].bulk_write([ReplaceOne({'_id': d['_id']}, d, upsert=True) for d in anteriores], ordered=True)
            resultado['encontrados'] += resposta.matched_count
            resultado['modificados'] += resposta.modified_count
            resultado['inseridos'] += resposta.upserted_count
        resultado['inseridos'] += len(novos)
        resultado['processados'] += len(bloco)
    logger.info('%s: %s', nome, resultado)
    return resultado


def importar_todos(db: Database, pasta: Path = PASTA_DADOS, lote: int = 1000) -> list[dict]:
    if not 1 <= lote <= 10000:
        raise ValueError('Tamanho de lote deve estar entre 1 e 10000')
    base = validar_base(pasta)
    db.command('ping')
    criar_indices(db)
    return [importar_colecao(db, nome, base[nome], lote) for nome in COLECOES]


def main():
    parser = argparse.ArgumentParser(description='Importa a base ANAC preparada, sem apagar coleções.')
    parser.add_argument('--pasta', type=Path, default=PASTA_DADOS)
    parser.add_argument('--lote', type=int, default=1000)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')
    try:
        for resultado in importar_todos(get_db(), args.pasta, args.lote):
            print(resultado)
    except Exception:
        logger.error('Importação interrompida. Corrija a causa e execute novamente; IDs estáveis evitam duplicação.')
        raise


if __name__ == '__main__':
    main()
