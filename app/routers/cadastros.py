import logging
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, Path, Response
from pydantic import BaseModel, ConfigDict, Field, ValidationError, create_model
from pymongo.database import Database

from app.database import get_db
from app.schemas import Aerodromo, Concessao, Documento, EmpresaAerea, Pista, serializar

IDENTIFICADOR = Annotated[str, Path(min_length=1, max_length=150)]
logger = logging.getLogger('api_aviacao.cadastros')


@dataclass(frozen=True)
class Cadastro:
    colecao: str
    modelo: type[Documento]
    prefixo: str
    tag: str
    imutaveis: tuple[str, ...] = ('id',)
    # (campo do documento, coleção alvo, campo alvo, o campo é uma lista?)
    referencias: tuple[tuple[str, str, str, bool], ...] = ()
    bloqueios: tuple[tuple[str, str, str], ...] = ()
    # campos únicos além do identificador, conferidos antes da inserção em lote
    campos_unicos: tuple[str, ...] = ()
    # campos que podem filtrar as operações em lote (PATCH e DELETE /lote)
    filtro_lote: tuple[str, ...] = ()


CADASTROS = (
    Cadastro('aerodromos', Aerodromo, '/aerodromos', 'Aeródromos',
             imutaveis=('id', 'codigo_oaci'),
             bloqueios=(('voos', 'origem_id', '_id'), ('voos', 'destino_id', '_id'),
                        ('pistas', 'aerodromo_id', '_id'),
                        ('concessoes', 'aeroportos_recorte_oaci', 'codigo_oaci')),
             campos_unicos=('codigo_oaci',),
             filtro_lote=('uf', 'tipo_uso')),
    Cadastro('empresas_aereas', EmpresaAerea, '/empresas', 'Empresas aéreas',
             imutaveis=('id', 'codigo_icao'),
             bloqueios=(('voos', 'empresa_icao', '_id'),),
             campos_unicos=('codigo_icao',),
             filtro_lote=('uf', 'situacao')),
    Cadastro('pistas', Pista, '/pistas', 'Pistas',
             referencias=(('aerodromo_id', 'aerodromos', '_id', False),),
             filtro_lote=('aerodromo_id',)),
    Cadastro('concessoes', Concessao, '/concessoes', 'Concessões',
             referencias=(('aeroportos_recorte_oaci', 'aerodromos', 'codigo_oaci', True),)),
)

LOTE_MAXIMO = 500


def para_bson(valor):
    if isinstance(valor, datetime):
        return valor.astimezone(timezone.utc)
    if isinstance(valor, date):
        return datetime.combine(valor, time.min, tzinfo=timezone.utc)
    if isinstance(valor, dict):
        return {k: para_bson(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [para_bson(v) for v in valor]
    return valor


def documento_de(modelo: Documento) -> dict:
    dados = modelo.model_dump()
    identificador = dados.pop('id')
    return {'_id': identificador, **para_bson(dados)}


def _buscar(db: Database, cadastro: Cadastro, id_registro: str) -> dict:
    documento = db[cadastro.colecao].find_one({'_id': id_registro})
    if documento is None:
        raise HTTPException(404, 'Registro não encontrado.')
    return documento


def _verificar_referencias(db: Database, cadastro: Cadastro, dados: dict) -> None:
    for campo, colecao, campo_alvo, lista in cadastro.referencias:
        valor = dados.get(campo)
        if valor is None:
            continue
        alvos = list(valor) if lista else [valor]
        existentes = set(db[colecao].distinct(campo_alvo, {campo_alvo: {'$in': alvos}}))
        faltando = [alvo for alvo in alvos if alvo not in existentes]
        if faltando:
            raise HTTPException(422, f'{campo} sem cadastro correspondente: {", ".join(faltando)}.')


def _verificar_imutaveis(cadastro: Cadastro, existente: dict, novos: dict) -> None:
    for campo in cadastro.imutaveis:
        if campo in novos and novos[campo] != existente.get(campo):
            raise HTTPException(422, f'O campo {campo} não pode ser alterado.')


def _verificar_bloqueios(db: Database, cadastro: Cadastro, id_registro: str) -> None:
    if not cadastro.bloqueios:
        return
    documento = _buscar(db, cadastro, id_registro)
    for colecao, campo, campo_origem in cadastro.bloqueios:
        if db[colecao].find_one({campo: documento[campo_origem]}, {'_id': 1}) is not None:
            logger.warning('Remoção bloqueada: %s id=%s referenciado por %s.%s',
                           cadastro.colecao, id_registro, colecao, campo)
            raise HTTPException(409, f'Não é possível remover: há registros em {colecao} que referenciam este cadastro.')


def _erros(exc: ValidationError) -> list[dict]:
    return [{'campo': '.'.join(str(p) for p in erro['loc']), 'mensagem': erro['msg']} for erro in exc.errors()]


def _filtro_lote(filtro: BaseModel) -> dict:
    valores = {campo: valor for campo, valor in filtro.model_dump().items() if valor is not None}
    if not valores:
        raise HTTPException(422, 'Informe pelo menos um filtro para a operação em lote.')
    return valores


def montar(cadastro: Cadastro) -> APIRouter:
    modelo = cadastro.modelo
    colecao = cadastro.colecao
    alteracao = create_model(
        f'{modelo.__name__}Alteracao',
        __config__=ConfigDict(extra='forbid'),
        **{campo: (info.annotation | None, None) for campo, info in modelo.model_fields.items() if campo != 'id'},
    )
    router = APIRouter(prefix=cadastro.prefixo, tags=[cadastro.tag])

    # As rotas /lote vêm antes das rotas /{id_registro}, para que "lote" não seja lido como identificador.
    @router.post('/lote', status_code=201, summary=f'Inserir vários {cadastro.tag.lower()} de uma vez')
    def inserir_lote(corpo: Annotated[list[modelo], Body(min_length=1, max_length=LOTE_MAXIMO)],
                     db: Database = Depends(get_db)):
        documentos = [documento_de(item) for item in corpo]
        ids = [d['_id'] for d in documentos]
        if len(set(ids)) != len(ids):
            raise HTTPException(409, 'Há identificadores repetidos no lote.')
        existentes = sorted(db[colecao].distinct('_id', {'_id': {'$in': ids}}))
        if existentes:
            raise HTTPException(409, f'Já existem registros com estes identificadores: {", ".join(existentes)}.')
        for campo in cadastro.campos_unicos:
            valores = [d[campo] for d in documentos]
            if len(set(valores)) != len(valores):
                raise HTTPException(409, f'Há valores repetidos de {campo} no lote.')
            if db[colecao].find_one({campo: {'$in': valores}}, {'_id': 1}) is not None:
                raise HTTPException(409, f'Já existe registro com algum valor de {campo} informado.')
        for documento in documentos:
            _verificar_referencias(db, cadastro, documento)
        db[colecao].insert_many(documentos, ordered=True)
        logger.info('Inseridos %d registros em %s (lote)', len(documentos), colecao)
        return {'inseridos': len(documentos)}

    if cadastro.filtro_lote:
        filtro_modelo = create_model(
            f'{modelo.__name__}FiltroLote', __config__=ConfigDict(extra='forbid'),
            **{campo: (str | None, Field(default=None, min_length=1, max_length=120))
               for campo in cadastro.filtro_lote},
        )
        alteracao_lote = create_model(
            f'{modelo.__name__}AlteracaoLote', __config__=ConfigDict(extra='forbid'),
            filtro=(filtro_modelo, ...),
            valores=(alteracao, ...),
        )

        @router.patch('/lote', summary=f'Alterar vários {cadastro.tag.lower()} filtrados')
        def alterar_lote(corpo: alteracao_lote, db: Database = Depends(get_db)):
            mongo_filtro = _filtro_lote(corpo.filtro)
            alteracoes = corpo.valores.model_dump(exclude_unset=True)
            if not alteracoes:
                raise HTTPException(422, 'Informe pelo menos um campo para alterar.')
            _verificar_imutaveis(cadastro, {}, alteracoes)
            registros = list(db[colecao].find(mongo_filtro))
            if len(registros) > LOTE_MAXIMO:
                raise HTTPException(422, f'O filtro atinge {len(registros)} registros; o máximo é {LOTE_MAXIMO}.')
            if not registros:
                return {'encontrados': 0, 'modificados': 0}
            campos = None
            for registro in registros:
                try:
                    validado = modelo.model_validate({**serializar(registro), **alteracoes})
                except ValidationError as exc:
                    raise HTTPException(422, detail=[{'id': registro['_id'], **erro}
                                                     for erro in _erros(exc)]) from exc
                documento = documento_de(validado)
                _verificar_referencias(db, cadastro, documento)
                campos = {campo: documento[campo] for campo in alteracoes}
            resultado = db[colecao].update_many({'_id': {'$in': [r['_id'] for r in registros]}}, {'$set': campos})
            logger.info('Alterados %d registros em %s (lote), campos=%s',
                        resultado.modified_count, colecao, sorted(alteracoes))
            return {'encontrados': resultado.matched_count, 'modificados': resultado.modified_count}

        @router.delete('/lote', summary=f'Remover vários {cadastro.tag.lower()} filtrados')
        def remover_lote(filtro: filtro_modelo, db: Database = Depends(get_db)):
            registros = list(db[colecao].find(_filtro_lote(filtro), {'_id': 1}))
            if len(registros) > LOTE_MAXIMO:
                raise HTTPException(422, f'O filtro atinge {len(registros)} registros; o máximo é {LOTE_MAXIMO}.')
            for registro in registros:
                _verificar_bloqueios(db, cadastro, registro['_id'])
            if not registros:
                return {'removidos': 0}
            resultado = db[colecao].delete_many({'_id': {'$in': [r['_id'] for r in registros]}})
            logger.info('Removidos %d registros de %s (lote)', resultado.deleted_count, colecao)
            return {'removidos': resultado.deleted_count}

    @router.post('', status_code=201, response_model=modelo,
                 summary=f'Inserir {cadastro.tag.lower()}')
    def inserir(body: modelo, db: Database = Depends(get_db)):
        documento = documento_de(body)
        if db[colecao].find_one({'_id': documento['_id']}, {'_id': 1}) is not None:
            raise HTTPException(409, 'Já existe registro com este identificador.')
        _verificar_referencias(db, cadastro, documento)
        db[colecao].insert_one(documento)
        logger.info('Inserido %s id=%s', colecao, documento['_id'])
        return serializar(_buscar(db, cadastro, documento['_id']))

    @router.put('/{id_registro}', response_model=modelo,
                summary=f'Substituir {cadastro.tag.lower()} pelo identificador')
    def substituir(id_registro: IDENTIFICADOR, body: modelo, db: Database = Depends(get_db)):
        if body.id != id_registro:
            raise HTTPException(422, 'O id do corpo deve ser igual ao id da URL.')
        existente = serializar(_buscar(db, cadastro, id_registro))
        _verificar_imutaveis(cadastro, existente, body.model_dump())
        documento = documento_de(body)
        _verificar_referencias(db, cadastro, documento)
        db[colecao].update_one({'_id': id_registro},
                               {'$set': {k: v for k, v in documento.items() if k != '_id'}})
        logger.info('Substituído %s id=%s', colecao, id_registro)
        return serializar(_buscar(db, cadastro, id_registro))

    @router.patch('/{id_registro}', response_model=modelo,
                  summary=f'Alterar campos de {cadastro.tag.lower()}')
    def alterar(id_registro: IDENTIFICADOR, body: alteracao, db: Database = Depends(get_db)):
        existente = serializar(_buscar(db, cadastro, id_registro))
        alteracoes = body.model_dump(exclude_unset=True)
        if not alteracoes:
            return existente
        _verificar_imutaveis(cadastro, existente, alteracoes)
        try:
            validado = modelo.model_validate({**existente, **alteracoes})
        except ValidationError as exc:
            raise HTTPException(422, detail=_erros(exc)) from exc
        documento = documento_de(validado)
        _verificar_referencias(db, cadastro, documento)
        db[colecao].update_one({'_id': id_registro},
                               {'$set': {k: v for k, v in documento.items() if k != '_id'}})
        logger.info('Alterado %s id=%s campos=%s', colecao, id_registro, sorted(alteracoes))
        return serializar(_buscar(db, cadastro, id_registro))

    @router.delete('/{id_registro}', status_code=204,
                   summary=f'Remover {cadastro.tag.lower()}')
    def remover(id_registro: IDENTIFICADOR, db: Database = Depends(get_db)):
        _buscar(db, cadastro, id_registro)
        _verificar_bloqueios(db, cadastro, id_registro)
        db[colecao].delete_one({'_id': id_registro})
        logger.info('Removido %s id=%s', colecao, id_registro)
        return Response(status_code=204)

    return router
