from datetime import datetime, time, timedelta, timezone

import pytest
from fastapi.testclient import TestClient
from pymongo.errors import ServerSelectionTimeoutError

from app.database import get_db
from app.main import app


@pytest.mark.parametrize('route,colecao,total', [
    ('voos','voos',64805), ('aerodromos','aerodromos',62), ('pistas','pistas',74),
    ('empresas','empresas_aereas',8), ('concessoes','concessoes',19)])
def test_listagem_paginada_e_detalhe(api, db, route, colecao, total):
    response = api.get(f'/{route}', params={'limite': 2})
    assert response.status_code == 200
    page = response.json()
    assert page['total'] == total and len(page['dados']) == 2
    assert page['total_paginas'] == (total + 1)//2
    row = page['dados'][0]
    assert '_id' not in row
    detail = api.get(f"/{route}/{row['id']}")
    assert detail.status_code == 200 and detail.json() == row
    missing = {'voos': '0'*24, 'pistas': '0'*24, 'empresas': 'ZZZ', 'aerodromos': '9999999999', 'concessoes': 'inexistente'}[route]
    assert api.get(f'/{route}/{missing}').status_code == 404


def test_paginacao_estavel_com_desempate(api):
    params = dict(ordenar_por='assentos', limite=13)
    first = api.get('/voos', params={**params, 'pagina':1}).json()
    second = api.get('/voos', params={**params, 'pagina':2}).json()
    combined = api.get('/voos', params={**params, 'limite':26}).json()
    assert first['dados']+second['dados'] == combined['dados']
    assert len({r['id'] for r in combined['dados']}) == 26
    empty = api.get('/voos',params={'pagina':100000, 'limite':100}).json()
    assert empty['dados'] == [] and empty['total'] == 64805


def test_filtros_combinados_com_resultado_independente(api, db):
    expected = db.voos.count_documents({'empresa_icao':'AZU','origem_oaci':'SBFZ',
        'competencia':'2026-09','situacao':'REALIZADO','medidas.atraso_partida_minutos':{'$gte':30,'$lte':120}})
    assert expected > 0
    result = api.get('/voos',params=dict(empresa='azu',origem='sbfz',competencia='2026-09',
        situacao='REALIZADO',atraso_minimo=30,atraso_maximo=120,ordenar_por='atraso_partida',ordem='desc')).json()
    assert result['total'] == expected
    values = [r['medidas']['atraso_partida_minutos'] for r in result['dados']]
    assert values == sorted(values, reverse=True)


def test_datas_incluem_ultimo_dia_e_respeitam_brasilia(api, db):
    zone = timezone(timedelta(hours=-3))
    start = datetime(2026,8,31,tzinfo=zone)
    end = datetime(2026,9,1,tzinfo=zone)
    expected = db.voos.count_documents({'horarios.partida_prevista':{'$gte':start,'$lt':end}})
    assert expected > 0
    response = api.get('/voos',params=dict(data_inicio='2026-08-31',data_fim='2026-08-31'))
    assert response.status_code == 200 and response.json()['total'] == expected
    for row in response.json()['dados']:
        parsed = datetime.fromisoformat(row['horarios']['partida_prevista'])
        assert start <= parsed < end
    assert api.get('/voos',params=dict(data_inicio='2026-08-01',data_fim='2026-10-31',campo_data='referencia')).json()['total'] == 64805


def test_operadores_in_or_and_ne_gt_lt(api, db):
    params = [('empresas','AZU'),('empresas','GLO'),('uf','CE'),('somente_atrasados','true'),
              ('atraso_inferior_a','60'),('situacao_diferente','CANCELADO')]
    expected = db.voos.count_documents({'empresa_icao':{'$in':['AZU','GLO']},
        '$or':[{'origem_uf':'CE'},{'destino_uf':'CE'}],
        'medidas.atraso_partida_minutos':{'$gt':0,'$lt':60},'situacao':{'$ne':'CANCELADO'}})
    result = api.get('/voos',params=params)
    assert result.status_code == 200 and result.json()['total'] == expected > 0


def test_nulos_nao_contam_como_zero_e_numeros_alfanumericos(api, db):
    page = api.get('/voos',params={'somente_atrasados':'false','limite':100}).json()
    assert page['total'] == db.voos.count_documents({'medidas.atraso_partida_minutos':0})
    assert all(r['medidas']['atraso_partida_minutos'] == 0 for r in page['dados'])
    raw = db.voos.find_one({'numero_voo': {'$regex':'[A-Z]'}})
    assert raw is not None
    assert api.get('/voos',params={'numero_voo':raw['numero_voo'].lower()}).json()['total'] > 0


def test_busca_trata_regex_como_texto_literal(api):
    assert api.get('/voos',params={'busca':'.*'}).json()['total'] == 0
    assert api.get('/aerodromos',params={'nome':'.*'}).json()['total'] == 0
    assert api.get('/voos',params={'busca':'FORTALEZA'}).json()['total'] > 0


def test_filtros_dos_cadastros(api, db):
    aerodromos = api.get('/aerodromos',params={'uf':'ce'}).json()
    assert aerodromos['total'] == db.aerodromos.count_documents({'uf':'CE'}) > 0
    airport = api.get('/aerodromos',params={'codigo_oaci':'sbfz'}).json()['dados'][0]
    assert api.get('/empresas/azu').json()['id'] == 'AZU'
    companies = api.get('/empresas',params={'nome':'azul'}).json()
    assert {r['codigo_icao'] for r in companies['dados']} == {'AZU', 'ACN'}
    tracks = api.get('/pistas',params={'aerodromo_id':airport['id'],'comprimento_minimo':2000,'luz_borda':'true'}).json()
    assert tracks['total'] > 0
    concessions = api.get('/concessoes',params={'aeroporto':'sbfz','data_inicio':'2017-01-01','data_fim':'2017-12-31'}).json()
    assert concessions['total'] == 1


@pytest.mark.parametrize('path', [
    '/voos?pagina=0','/voos?limite=101','/voos?ordem=errada', '/voos?ordenar_por=$where',
    '/voos?data_inicio=2026-09-01&data_fim=2026-08-01', '/voos?data_inicio=2026-02-30',
    '/voos?atraso_minimo=50&atraso_maximo=10','/voos?atraso_minimo=-1',
    '/voos?assentos_minimos=40&assentos_maximos=20', '/voos?empresas=AZUL',
    '/voos?uf=ZZ','/voos?empresa[$ne]=AZU&empresa=$ne', '/voos?busca=%20%20',
    '/voos/nao-e-um-id', '/pistas/id-invalido','/aerodromos/abc','/empresas/123',
    '/concessoes/id%20com%20espaco', '/pistas?comprimento_minimo=nan',
    '/pistas?comprimento_minimo=2000&comprimento_maximo=1000',
    '/concessoes?prazo_minimo=50&prazo_maximo=10', '/voos?data_fim=9999-12-31',
])
def test_entradas_invalidas_retornam_422(api, path):
    assert api.get(path).status_code == 422


def test_sistema_documentacao_e_rotas_de_consulta(api):
    assert api.get('/').status_code == 200
    assert api.get('/health').json()['mongodb'] == 'conectado'
    assert api.get('/docs').status_code == 200
    schema = api.get('/openapi.json').json()
    assert set(schema['paths']['/voos']) == {'get'}
    assert set(schema['paths']['/aerodromos']) == {'get', 'post'}
    assert set(schema['paths']['/aerodromos/{id_registro}']) == {'get', 'put', 'patch', 'delete'}
    assert len(schema['paths']) == 19
    assert set(schema['paths']['/estatisticas/empresas']) == {'get'}
    assert set(schema['paths']['/pistas/lote']) == {'post', 'patch', 'delete'}
    assert set(schema['paths']['/concessoes/lote']) == {'post'}
    assert api.post('/voos',json={}).status_code == 405


def test_falha_mongodb_retorna_503_sem_expor_detalhes():
    class Indisponivel:
        def command(self, *args):
            raise ServerSelectionTimeoutError('detalhe interno que não deve sair na resposta')
    app.dependency_overrides[get_db] = lambda: Indisponivel()
    try:
        with TestClient(app) as client:
            response = client.get('/health')
        assert response.status_code == 503
        assert 'detalhe interno' not in response.text
    finally:
        app.dependency_overrides.clear()
