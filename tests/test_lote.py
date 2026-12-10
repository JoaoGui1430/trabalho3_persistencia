import pytest

# UF "XX" não existe na base real, então os filtros em lote só atingem os registros criados aqui.
UF_TESTE = 'XX'
AERO_A, AERO_B = '9000000021', '9000000022'
PISTA_A, PISTA_B = 'a' * 24, 'b' * 24


def aerodromo(id_, codigo, **campos):
    base = dict(id=id_, ciad='9998', codigo_oaci=codigo, nome=f'Teste {id_}', municipio='Teste', uf=UF_TESTE,
                pais='BRASIL', tipo_uso='Público', situacao='Operacional',
                localizacao=dict(latitude=None, longitude=None, altitude_m=None,
                                 latitude_original=None, longitude_original=None),
                operacao_diurna=None, operacao_noturna=None, municipio_servido=None, uf_servido=None,
                classe_rbac_153=None, classe_rbac_107=None, certificacao_operacional=None,
                validade_cadastro=None, restricao=None)
    return {**base, **campos}


def pista(id_, aerodromo_id):
    return dict(id=id_, aerodromo_id=aerodromo_id, pista_id='1', comprimento_m=1500.0, largura_m=30.0,
                resistencia=None, pavimento=None, codigo_referencia=None, cabeceira_menor_id=None,
                regra_cabeceira_menor=None, cabeceira_maior_id=None, regra_cabeceira_maior=None,
                luz_eixo_pista=None, luz_borda_pista=None, possui_variantes_cadastro=False)


@pytest.fixture
def limpo(db):
    def remover():
        db.pistas.delete_many({'_id': {'$in': [PISTA_A, PISTA_B]}})
        db.aerodromos.delete_many({'_id': {'$in': [AERO_A, AERO_B]}})
    remover()
    yield
    remover()


def test_insercao_em_lote_de_pistas(api, db, limpo):
    db.aerodromos.insert_one({'_id': AERO_A, **{k: v for k, v in aerodromo(AERO_A, 'TSTB').items() if k != 'id'}})
    response = api.post('/pistas/lote', json=[pista(PISTA_A, AERO_A), pista(PISTA_B, AERO_A)])
    assert response.status_code == 201 and response.json() == {'inseridos': 2}
    assert api.get(f'/pistas/{PISTA_B}').status_code == 200


def test_lote_com_identificador_repetido_nao_grava_nada(api, db, limpo):
    db.aerodromos.insert_one({'_id': AERO_A, **{k: v for k, v in aerodromo(AERO_A, 'TSTB').items() if k != 'id'}})
    response = api.post('/pistas/lote', json=[pista(PISTA_A, AERO_A), pista(PISTA_A, AERO_A)])
    assert response.status_code == 409
    assert db.pistas.count_documents({'_id': PISTA_A}) == 0


def test_lote_com_referencia_inexistente_nao_grava_nada(api, db, limpo):
    db.aerodromos.insert_one({'_id': AERO_A, **{k: v for k, v in aerodromo(AERO_A, 'TSTB').items() if k != 'id'}})
    response = api.post('/pistas/lote', json=[pista(PISTA_A, AERO_A), pista(PISTA_B, '9999999999')])
    assert response.status_code == 422
    assert db.pistas.count_documents({'_id': {'$in': [PISTA_A, PISTA_B]}}) == 0


def test_lote_de_aerodromos_recusa_codigo_oaci_repetido(api, limpo):
    assert api.post('/aerodromos/lote', json=[aerodromo(AERO_A, 'TSTB'), aerodromo(AERO_B, 'TSTB')]).status_code == 409
    assert api.post('/aerodromos/lote', json=[aerodromo(AERO_A, 'TSTB')]).status_code == 201
    assert api.post('/aerodromos/lote', json=[aerodromo(AERO_B, 'TSTB')]).status_code == 409


def test_alteracao_em_lote_por_filtro(api, limpo):
    api.post('/aerodromos/lote', json=[aerodromo(AERO_A, 'TSTB'), aerodromo(AERO_B, 'TSTC')])
    response = api.patch('/aerodromos/lote', json={'filtro': {'uf': UF_TESTE},
                                                   'valores': {'restricao': 'Alteração em lote'}})
    assert response.status_code == 200 and response.json() == {'encontrados': 2, 'modificados': 2}
    for id_ in (AERO_A, AERO_B):
        assert api.get(f'/aerodromos/{id_}').json()['restricao'] == 'Alteração em lote'


def test_alteracao_em_lote_recusa_identificadores_e_filtro_vazio(api, limpo):
    api.post('/aerodromos/lote', json=[aerodromo(AERO_A, 'TSTB')])
    assert api.patch('/aerodromos/lote', json={'filtro': {'uf': UF_TESTE},
                                               'valores': {'codigo_oaci': 'ZZZZ'}}).status_code == 422
    assert api.patch('/aerodromos/lote', json={'filtro': {},
                                               'valores': {'restricao': 'x'}}).status_code == 422


def test_remocao_em_lote_respeita_bloqueios(api, db, limpo):
    api.post('/aerodromos/lote', json=[aerodromo(AERO_A, 'TSTB'), aerodromo(AERO_B, 'TSTC')])
    api.post('/pistas/lote', json=[pista(PISTA_A, AERO_A)])

    bloqueado = api.request('DELETE', '/aerodromos/lote', json={'uf': UF_TESTE})
    assert bloqueado.status_code == 409
    assert db.aerodromos.count_documents({'_id': {'$in': [AERO_A, AERO_B]}}) == 2

    assert api.request('DELETE', '/pistas/lote', json={'aerodromo_id': AERO_A}).json() == {'removidos': 1}
    assert api.request('DELETE', '/aerodromos/lote', json={'uf': UF_TESTE}).json() == {'removidos': 2}
    assert db.aerodromos.count_documents({'_id': {'$in': [AERO_A, AERO_B]}}) == 0


def test_remocao_em_lote_sem_filtro_e_recusada(api, limpo):
    assert api.request('DELETE', '/pistas/lote', json={}).status_code == 422
