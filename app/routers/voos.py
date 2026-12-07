from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from pymongo.database import Database

from app.consultas import Paginacao, datas, detalhe, intervalo, paginar, texto_parcial, uf_validada
from app.database import get_db
from app.schemas import Pagina, Voo

router = APIRouter(prefix='/voos', tags=['Voos'])


@router.get('', response_model=Pagina[Voo], summary='Listar e filtrar voos')
def listar_voos(
    empresa: str | None = Query(None, pattern=r'^[A-Za-z]{3}$'),
    empresas: list[str] | None = Query(None, max_length=20, description='Repita o parâmetro: empresas=AZU&empresas=GLO'),
    origem: str | None = Query(None, pattern=r'^[A-Za-z0-9]{4}$'),
    destino: str | None = Query(None, pattern=r'^[A-Za-z0-9]{4}$'),
    uf: str | None = Query(None, pattern=r'^[A-Za-z]{2}$', description='UF de origem OU destino'),
    situacao: Literal['REALIZADO', 'CANCELADO'] | None = None,
    situacao_diferente: Literal['REALIZADO', 'CANCELADO'] | None = None,
    competencia: str | None = Query(None, pattern=r'^\d{4}-(0[1-9]|1[0-2])$'),
    numero_voo: str | None = Query(None, min_length=1, max_length=10, pattern=r'^[A-Za-z0-9]+$'),
    busca: str | None = Query(None, min_length=1, max_length=120, pattern=r'.*\S.*', description='Trecho literal do nome da empresa ou descrição dos aeroportos'),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    campo_data: Literal['partida_prevista', 'partida_real', 'chegada_prevista', 'chegada_real', 'referencia'] = 'partida_prevista',
    atraso_minimo: int | None = Query(None, ge=0, le=100000),
    atraso_maximo: int | None = Query(None, ge=0, le=100000),
    atraso_inferior_a: int | None = Query(None, ge=0, le=100000, description='Limite exclusivo, em minutos'),
    somente_atrasados: bool | None = Query(None, description='Considera o atraso de partida e exige horários previstos e reais'),
    assentos_minimos: int | None = Query(None, ge=0, le=10000),
    assentos_maximos: int | None = Query(None, ge=0, le=10000),
    ordenar_por: Literal['partida_prevista', 'partida_real', 'referencia', 'numero_voo', 'atraso_partida', 'assentos', 'id'] = 'partida_prevista',
    paginacao: Paginacao = Depends(),
    db: Database = Depends(get_db),
):
    condicoes = []
    for campo, valor in [('empresa_icao', empresa), ('origem_oaci', origem), ('destino_oaci', destino)]:
        if valor:
            condicoes.append({campo: valor.upper()})
    if empresas is not None:
        if not empresas or any(len(c) != 3 or not c.isascii() or not c.isalpha() for c in empresas):
            raise HTTPException(422, 'Cada empresa deve ter um código ICAO com três letras.')
        condicoes.append({'empresa_icao': {'$in': sorted({c.upper() for c in empresas})}})
    if uf:
        valor = uf_validada(uf)
        condicoes.append({'$or': [{'origem_uf': valor}, {'destino_uf': valor}]})
    if situacao:
        condicoes.append({'situacao': situacao})
    if situacao_diferente:
        condicoes.append({'situacao': {'$ne': situacao_diferente}})
    if competencia:
        condicoes.append({'competencia': competencia})
    if numero_voo:
        condicoes.append({'numero_voo': numero_voo.upper()})
    if busca:
        condicoes.append({'$or': [{c: texto_parcial(busca)} for c in
            ('empresa_nome_vra', 'origem_descricao', 'destino_descricao')]})
    range_data = datas(data_inicio, data_fim, horario=campo_data != 'referencia')
    if range_data:
        chave = 'referencia' if campo_data == 'referencia' else f'horarios.{campo_data}'
        condicoes.append({chave: range_data})
    range_atraso = intervalo(atraso_minimo, atraso_maximo, 'Atraso')
    if range_atraso:
        condicoes.append({'medidas.atraso_partida_minutos': range_atraso})
    if atraso_inferior_a is not None:
        condicoes.append({'medidas.atraso_partida_minutos': {'$lt': atraso_inferior_a}})
    if somente_atrasados is not None:
        condicoes.append({'medidas.atraso_partida_minutos': {'$gt' if somente_atrasados else '$lte': 0}})
    range_assentos = intervalo(assentos_minimos, assentos_maximos, 'Assentos')
    if range_assentos:
        condicoes.append({'numero_assentos': range_assentos})
    filtro = {'$and': condicoes} if condicoes else {}
    campos = dict(partida_prevista='horarios.partida_prevista', partida_real='horarios.partida_real',
                  referencia='referencia', numero_voo='numero_voo', atraso_partida='medidas.atraso_partida_minutos',
                  assentos='numero_assentos', id='_id')
    return paginar(db, 'voos', filtro, paginacao, campos[ordenar_por])


@router.get('/{id_voo}', response_model=Voo, summary='Consultar registro de voo pelo identificador')
def consultar_voo(id_voo: str = Path(pattern=r'^[a-f0-9]{24}$'), db: Database = Depends(get_db)):
    return detalhe(db, 'voos', id_voo)
