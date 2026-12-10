import pytest

AEROPORTO_EXISTENTE = '67'
EMPRESA_EXISTENTE = 'AZU'

AERODROMO_ID = '9000000001'
EMPRESA_ID = 'ZZT'
PISTA_ID = 'f' * 24
CONCESSAO_ID = 'teste-crud-concessao'


def aerodromo(**campos):
    base = dict(id=AERODROMO_ID, ciad='9999', codigo_oaci='TSTA', nome='Aeródromo de teste',
                municipio='Teste', uf='CE', pais='BRASIL', tipo_uso='Público', situacao='Operacional',
                localizacao=dict(latitude=-3.7, longitude=-38.5, altitude_m=10.0,
                                 latitude_original=None, longitude_original=None),
                operacao_diurna=None, operacao_noturna=None, municipio_servido=None, uf_servido=None,
                classe_rbac_153=None, classe_rbac_107=None, certificacao_operacional=None,
                validade_cadastro=None, restricao=None)
    return {**base, **campos}


def empresa(**campos):
    base = dict(id=EMPRESA_ID, codigo_icao=EMPRESA_ID, razao_social='Empresa de teste',
                estrangeira_fonte=None, servicos=None, endereco=None, cidade=None, uf=None,
                cep=None, telefone=None, email=None, instrumento_autorizacao=None,
                data_instrumento=None, situacao=None, data_atualizacao_fonte='2026-04-06')
    return {**base, **campos}


def pista(**campos):
    base = dict(id=PISTA_ID, aerodromo_id=AEROPORTO_EXISTENTE, pista_id='9', comprimento_m=2000.0,
                largura_m=45.0, resistencia=None, pavimento='ASFALTO', codigo_referencia=None,
                cabeceira_menor_id=None, regra_cabeceira_menor=None, cabeceira_maior_id=None,
                regra_cabeceira_maior=None, luz_eixo_pista=None, luz_borda_pista=True,
                possui_variantes_cadastro=False)
    return {**base, **campos}


def concessao(**campos):
    base = dict(id=CONCESSAO_ID, contrato='Contrato de teste', objeto='Objeto de teste',
                codigos_iata=[], concessionaria='Concessionária de teste', cnpj='12345678000199',
                cnpj_tem_14_digitos=True, data_assinatura='2017-01-01', data_eficacia='2017-02-01',
                prazo_anos=30, aeroportos_oaci=['SBFZ'], aeroportos_recorte_oaci=['SBFZ'],
                data_atualizacao_fonte='2026-08-01')
    return {**base, **campos}


@pytest.fixture
def limpo(db):
    colecoes = ('aerodromos', 'empresas_aereas', 'pistas', 'concessoes')
    ids = (AERODROMO_ID, EMPRESA_ID, PISTA_ID, CONCESSAO_ID)

    def remover():
        for colecao, identificador in zip(colecoes, ids):
            db[colecao].delete_many({'_id': identificador})

    remover()
    yield
    remover()


def test_aerodromo_crud_completo(api, db, limpo):
    criado = api.post('/aerodromos', json=aerodromo())
    assert criado.status_code == 201 and criado.json()['id'] == AERODROMO_ID
    assert api.get(f'/aerodromos/{AERODROMO_ID}').json()['nome'] == 'Aeródromo de teste'

    alterado = api.patch(f'/aerodromos/{AERODROMO_ID}', json={'nome': 'Nome alterado'})
    assert alterado.status_code == 200 and alterado.json()['nome'] == 'Nome alterado'
    assert db.aerodromos.find_one({'_id': AERODROMO_ID})['nome'] == 'Nome alterado'

    substituido = api.put(f'/aerodromos/{AERODROMO_ID}', json=aerodromo(nome='Substituído', municipio='Outro'))
    assert substituido.status_code == 200 and substituido.json()['municipio'] == 'Outro'

    assert api.delete(f'/aerodromos/{AERODROMO_ID}').status_code == 204
    assert api.get(f'/aerodromos/{AERODROMO_ID}').status_code == 404


def test_insercao_duplicada_retorna_409(api, limpo):
    assert api.post('/aerodromos', json=aerodromo()).status_code == 201
    assert api.post('/aerodromos', json=aerodromo()).status_code == 409
    outro_id = aerodromo(id='9000000002')
    assert api.post('/aerodromos', json=outro_id).status_code == 409
    api.delete(f'/aerodromos/{AERODROMO_ID}')


def test_entrada_invalida_retorna_422(api, limpo):
    assert api.post('/aerodromos', json=aerodromo(codigo_oaci='xx')).status_code == 422
    assert api.post('/aerodromos', json={'id': AERODROMO_ID}).status_code == 422


def test_identificadores_nao_podem_mudar(api, limpo):
    api.post('/aerodromos', json=aerodromo())
    response = api.patch(f'/aerodromos/{AERODROMO_ID}', json={'codigo_oaci': 'OUTR'})
    assert response.status_code == 422
    response = api.put(f'/aerodromos/{AERODROMO_ID}', json=aerodromo(id='9000000002'))
    assert response.status_code == 422
    api.delete(f'/aerodromos/{AERODROMO_ID}')


def test_patch_valida_o_documento_resultante(api, limpo):
    api.post('/aerodromos', json=aerodromo())
    response = api.patch(f'/aerodromos/{AERODROMO_ID}', json={'uf': 'Z'})
    assert response.status_code == 422
    assert api.patch(f'/aerodromos/{AERODROMO_ID}', json={'campo_inexistente': 1}).status_code == 422
    api.delete(f'/aerodromos/{AERODROMO_ID}')


def test_put_exige_id_igual_ao_da_url(api, limpo):
    api.post('/aerodromos', json=aerodromo())
    assert api.put(f'/aerodromos/{AERODROMO_ID}', json=aerodromo(id='9000000003')).status_code == 422
    api.delete(f'/aerodromos/{AERODROMO_ID}')


def test_remocao_de_aerodromo_com_voos_e_bloqueada(api, db, limpo):
    assert db.voos.count_documents({'origem_id': AEROPORTO_EXISTENTE}, limit=1) == 1
    response = api.delete(f'/aerodromos/{AEROPORTO_EXISTENTE}')
    assert response.status_code == 409
    assert api.get(f'/aerodromos/{AEROPORTO_EXISTENTE}').status_code == 200


def test_remocao_de_empresa_com_voos_e_bloqueada(api, db, limpo):
    assert api.delete(f'/empresas/{EMPRESA_EXISTENTE}').status_code == 409
    assert api.get(f'/empresas/{EMPRESA_EXISTENTE}').status_code == 200


def test_empresa_crud_completo(api, limpo):
    assert api.post('/empresas', json=empresa()).status_code == 201
    assert api.get(f'/empresas/{EMPRESA_ID}').json()['razao_social'] == 'Empresa de teste'
    assert api.patch(f'/empresas/{EMPRESA_ID}', json={'situacao': 'ATIVA'}).json()['situacao'] == 'ATIVA'
    assert api.patch(f'/empresas/{EMPRESA_ID}', json={'codigo_icao': 'OUT'}).status_code == 422
    assert api.delete(f'/empresas/{EMPRESA_ID}').status_code == 204


def test_pista_exige_aerodromo_existente(api, limpo):
    assert api.post('/pistas', json=pista(aerodromo_id='9999999999')).status_code == 422
    assert api.post('/pistas', json=pista()).status_code == 201
    assert api.patch(f'/pistas/{PISTA_ID}', json={'aerodromo_id': '9999999999'}).status_code == 422
    assert api.delete(f'/pistas/{PISTA_ID}').status_code == 204
    assert api.delete(f'/pistas/{PISTA_ID}').status_code == 404


def test_concessao_exige_aeroportos_do_recorte(api, limpo):
    assert api.post('/concessoes', json=concessao(aeroportos_recorte_oaci=['ZZZZ'])).status_code == 422
    assert api.post('/concessoes', json=concessao()).status_code == 201
    assert api.delete(f'/concessoes/{CONCESSAO_ID}').status_code == 204


def test_cadastros_nao_aceitam_operacoes_fora_do_crud(api):
    assert api.delete('/voos/' + '0' * 24).status_code == 405
    assert api.put('/voos/' + '0' * 24, json={}).status_code == 405
    assert api.patch('/voos/' + '0' * 24, json={}).status_code == 405


@pytest.mark.parametrize('em_lote', [False, True])
def test_empresa_com_id_divergente_e_recusada_sem_gravar(api, db, limpo, em_lote):
    invalida = empresa(codigo_icao='ZZU')
    if em_lote:
        response = api.post('/empresas/lote', json=[
            empresa(), empresa(id='ZZU', codigo_icao='ZZT')])
    else:
        response = api.post('/empresas', json=invalida)
    assert response.status_code == 422
    assert 'id deve ser igual' in response.text
    assert db.empresas_aereas.count_documents({'_id': {'$in': [EMPRESA_ID, 'ZZU']}}) == 0


def test_lote_verifica_codigo_icao_existente_antes_de_gravar(api, db, limpo):
    legado = empresa(id='ZZV', codigo_icao=EMPRESA_ID)
    legado['_id'] = legado.pop('id')
    db.empresas_aereas.insert_one(legado)
    try:
        response = api.post('/empresas/lote', json=[
            empresa(id='ZZU', codigo_icao='ZZU'), empresa()])
        assert response.status_code == 409
        assert db.empresas_aereas.count_documents({'_id': {'$in': [EMPRESA_ID, 'ZZU']}}) == 0
        assert db.empresas_aereas.find_one({'_id': 'ZZV'})['codigo_icao'] == EMPRESA_ID
    finally:
        db.empresas_aereas.delete_many({'_id': {'$in': ['ZZU', 'ZZV']}})


def test_lote_de_empresas_validas_pode_ser_consultado_por_icao(api, db, limpo):
    try:
        response = api.post('/empresas/lote', json=[empresa(), empresa(id='ZZU', codigo_icao='ZZU')])
        assert response.status_code == 201
        assert response.json() == {'inseridos': 2}
        for codigo in (EMPRESA_ID, 'ZZU'):
            detail = api.get(f'/empresas/{codigo}')
            assert detail.status_code == 200
            assert detail.json()['id'] == detail.json()['codigo_icao'] == codigo
    finally:
        db.empresas_aereas.delete_many({'_id': 'ZZU'})


@pytest.mark.parametrize('em_lote', [False, True])
def test_remocao_de_aerodromo_referenciado_por_concessao_e_bloqueada(api, db, limpo, em_lote):
    assert api.post('/aerodromos', json=aerodromo(uf='XX')).status_code == 201
    contrato = concessao(aeroportos_oaci=['TSTA'], aeroportos_recorte_oaci=['TSTA'])
    assert api.post('/concessoes', json=contrato).status_code == 201
    id_livre = '9000000002'
    try:
        if em_lote:
            assert api.post('/aerodromos', json=aerodromo(id=id_livre, codigo_oaci='TSTB', uf='XX')).status_code == 201
            response = api.request('DELETE', '/aerodromos/lote', json={'uf': 'XX'})
            assert db.aerodromos.find_one({'_id': id_livre}) is not None
        else:
            response = api.delete(f'/aerodromos/{AERODROMO_ID}')
        assert response.status_code == 409
        assert 'concessoes' in response.json()['detail']
        assert api.get(f'/aerodromos/{AERODROMO_ID}').status_code == 200
        assert api.get(f'/concessoes/{CONCESSAO_ID}').status_code == 200
        assert api.delete(f'/concessoes/{CONCESSAO_ID}').status_code == 204
        assert api.delete(f'/aerodromos/{AERODROMO_ID}').status_code == 204
    finally:
        db.aerodromos.delete_many({'_id': id_livre})
