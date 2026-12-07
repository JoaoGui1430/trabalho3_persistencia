import re
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from fastapi import HTTPException, Query
from pymongo.database import Database

from app.schemas import serializar

UFS = set('AC AL AP AM BA CE DF ES GO MA MT MS MG PA PB PR PE PI RJ RN RS RO RR SC SP SE TO'.split())


class Paginacao:
    def __init__(self, pagina: int = Query(1, ge=1, le=100000),
                 limite: int = Query(20, ge=1, le=100),
                 ordem: Literal['asc', 'desc'] = Query('asc')):
        self.pagina, self.limite, self.ordem = pagina, limite, ordem


def texto_exato(valor: str) -> dict:
    return {'$regex': '^' + re.escape(valor.strip()) + '$', '$options': 'i'}


def texto_parcial(valor: str) -> dict:
    return {'$regex': re.escape(valor.strip()), '$options': 'i'}


def uf_validada(uf: str) -> str:
    uf = uf.upper()
    if uf not in UFS:
        raise HTTPException(422, 'UF inválida.')
    return uf


def intervalo(minimo, maximo, nome: str) -> dict:
    if minimo is not None and maximo is not None and minimo > maximo:
        raise HTTPException(422, f'{nome}: mínimo não pode ser maior que máximo.')
    return {k: v for k, v in (('$gte', minimo), ('$lte', maximo)) if v is not None}


def datas(inicio: date | None, fim: date | None, *, horario=False) -> dict:
    if any(d and not 1900 <= d.year <= 2100 for d in (inicio, fim)):
        raise HTTPException(422, 'Use datas entre os anos 1900 e 2100.')
    if inicio and fim and inicio > fim:
        raise HTTPException(422, 'data_inicio não pode ser posterior a data_fim.')
    zone = timezone(timedelta(hours=-3)) if horario else timezone.utc
    result = {}
    if inicio:
        result['$gte'] = datetime.combine(inicio, time.min, tzinfo=zone)
    if fim:

        result['$lt'] = datetime.combine(fim + timedelta(days=1), time.min, tzinfo=zone)
    return result


def paginar(db: Database, colecao: str, filtro: dict, parametros: Paginacao, campo: str):
    sentido = 1 if parametros.ordem == 'asc' else -1
    ordenacao = [(campo, sentido)]
    if campo != '_id':
        ordenacao.append(('_id', sentido))
    total = db[colecao].count_documents(filtro)
    cursor = (db[colecao].find(filtro).sort(ordenacao)
              .skip((parametros.pagina - 1) * parametros.limite).limit(parametros.limite))
    return dict(total=total, pagina=parametros.pagina, limite=parametros.limite,
                total_paginas=(total + parametros.limite - 1) // parametros.limite,
                dados=[serializar(doc) for doc in cursor])


def detalhe(db: Database, colecao: str, id_documento: str):
    documento = db[colecao].find_one({'_id': id_documento})
    if documento is None:
        raise HTTPException(404, 'Registro não encontrado.')
    return serializar(documento)
