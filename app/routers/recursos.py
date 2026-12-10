from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Path, Query
from pymongo.database import Database

from app.consultas import Paginacao, datas, detalhe, intervalo, paginar, texto_exato, texto_parcial, uf_validada
from app.database import get_db
from app.schemas import Aerodromo, Concessao, EmpresaAerea, Pagina, Pista

router = APIRouter()


@router.get('/aerodromos', response_model=Pagina[Aerodromo], tags=['Aeródromos'])
def listar_aerodromos(
    uf: str | None = Query(None, pattern=r'^[A-Za-z]{2}$'),
    codigo_oaci: str | None = Query(None, pattern=r'^[A-Za-z0-9]{4}$'),
    nome: str | None = Query(None, min_length=1, max_length=120, pattern=r'.*\S.*'),
    municipio: str | None = Query(None, min_length=1, max_length=120, pattern=r'.*\S.*'),
    tipo_uso: Literal['Público', 'Privado'] | None = None,
    ordenar_por: Literal['nome', 'municipio', 'uf', 'id'] = 'nome',
    paginacao: Paginacao = Depends(), db: Database = Depends(get_db),
):
    filtro = {}
    if uf: filtro['uf'] = uf_validada(uf)
    if codigo_oaci: filtro['codigo_oaci'] = codigo_oaci.upper()
    if nome: filtro['nome'] = texto_parcial(nome)
    if municipio: filtro['municipio'] = texto_exato(municipio)
    if tipo_uso: filtro['tipo_uso'] = tipo_uso
    return paginar(db, 'aerodromos', filtro, paginacao, '_id' if ordenar_por == 'id' else ordenar_por)


@router.get('/aerodromos/{id_registro}', response_model=Aerodromo, tags=['Aeródromos'])
def consultar_aerodromo(id_registro: str = Path(pattern=r'^\d{1,10}$'), db: Database = Depends(get_db)):
    return detalhe(db, 'aerodromos', id_registro)


@router.get('/empresas', response_model=Pagina[EmpresaAerea], tags=['Empresas aéreas'])
def listar_empresas(
    codigo_icao: str | None = Query(None, pattern=r'^[A-Za-z]{3}$'),
    nome: str | None = Query(None, min_length=1, max_length=150, pattern=r'.*\S.*'),
    uf: str | None = Query(None, pattern=r'^[A-Za-z]{2}$'),
    situacao: str | None = Query(None, min_length=1, max_length=50, pattern=r'.*\S.*'),
    ordenar_por: Literal['razao_social', 'codigo_icao', 'uf', 'id'] = 'razao_social',
    paginacao: Paginacao = Depends(), db: Database = Depends(get_db),
):
    filtro = {}
    if codigo_icao: filtro['codigo_icao'] = codigo_icao.upper()
    if nome: filtro['razao_social'] = texto_parcial(nome)
    if uf: filtro['uf'] = uf_validada(uf)
    if situacao: filtro['situacao'] = texto_exato(situacao)
    return paginar(db, 'empresas_aereas', filtro, paginacao, '_id' if ordenar_por == 'id' else ordenar_por)


@router.get('/empresas/{id_registro}', response_model=EmpresaAerea, tags=['Empresas aéreas'])
def consultar_empresa(id_registro: str = Path(pattern=r'^[A-Za-z]{3}$'), db: Database = Depends(get_db)):
    return detalhe(db, 'empresas_aereas', id_registro.upper())


@router.get('/pistas', response_model=Pagina[Pista], tags=['Pistas'])
def listar_pistas(
    aerodromo_id: str | None = Query(None, pattern=r'^\d{1,10}$'),
    pavimento: str | None = Query(None, min_length=1, max_length=100, pattern=r'.*\S.*'),
    comprimento_minimo: float | None = Query(None, ge=0, le=100000, allow_inf_nan=False),
    comprimento_maximo: float | None = Query(None, ge=0, le=100000, allow_inf_nan=False),
    luz_borda: bool | None = None,
    ordenar_por: Literal['comprimento_m', 'largura_m', 'pista_id', 'id'] = 'comprimento_m',
    paginacao: Paginacao = Depends(), db: Database = Depends(get_db),
):
    filtro = {}
    if aerodromo_id: filtro['aerodromo_id'] = aerodromo_id
    if pavimento: filtro['pavimento'] = texto_exato(pavimento)
    comprimentos = intervalo(comprimento_minimo, comprimento_maximo, 'Comprimento')
    if comprimentos: filtro['comprimento_m'] = comprimentos
    if luz_borda is not None: filtro['luz_borda_pista'] = luz_borda
    return paginar(db, 'pistas', filtro, paginacao, '_id' if ordenar_por == 'id' else ordenar_por)


@router.get('/pistas/{id_registro}', response_model=Pista, tags=['Pistas'])
def consultar_pista(id_registro: str = Path(pattern=r'^[a-f0-9]{24}$'), db: Database = Depends(get_db)):
    return detalhe(db, 'pistas', id_registro)


@router.get('/concessoes', response_model=Pagina[Concessao], tags=['Concessões'])
def listar_concessoes(
    aeroporto: str | None = Query(None, pattern=r'^[A-Za-z0-9]{4}$'),
    concessionaria: str | None = Query(None, min_length=1, max_length=150, pattern=r'.*\S.*'),
    data_inicio: date | None = None,
    data_fim: date | None = None,
    prazo_minimo: int | None = Query(None, ge=1, le=200),
    prazo_maximo: int | None = Query(None, ge=1, le=200),
    ordenar_por: Literal['data_assinatura', 'prazo_anos', 'concessionaria', 'id'] = 'data_assinatura',
    paginacao: Paginacao = Depends(), db: Database = Depends(get_db),
):
    filtro = {}
    if aeroporto: filtro['aeroportos_recorte_oaci'] = aeroporto.upper()
    if concessionaria: filtro['concessionaria'] = texto_parcial(concessionaria)
    periodo = datas(data_inicio, data_fim)
    if periodo: filtro['data_assinatura'] = periodo
    prazos = intervalo(prazo_minimo, prazo_maximo, 'Prazo')
    if prazos: filtro['prazo_anos'] = prazos
    return paginar(db, 'concessoes', filtro, paginacao, '_id' if ordenar_por == 'id' else ordenar_por)


@router.get('/concessoes/{id_registro}', response_model=Concessao, tags=['Concessões'])
def consultar_concessao(id_registro: str = Path(min_length=1, max_length=100, pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$'),
                       db: Database = Depends(get_db)):
    return detalhe(db, 'concessoes', id_registro)
