import pytest


def test_meses_batem_com_relatorio_de_preparacao(api):
    response = api.get('/estatisticas/meses')
    assert response.status_code == 200
    meses = response.json()
    assert [m['competencia'] for m in meses] == ['2026-08', '2026-09', '2026-10']
    assert [m['voos'] for m in meses] == [21908, 21364, 21533]
    assert sum(m['voos'] for m in meses) == 64805


def test_empresas_contagens_conferem_com_o_banco(api, db):
    rows = api.get('/estatisticas/empresas').json()
    assert sum(r['voos'] for r in rows) == 64805
    assert sum(r['cancelados'] for r in rows) == db.voos.count_documents({'situacao': 'CANCELADO'}) == 696
    for row in rows:
        assert row['voos'] == db.voos.count_documents({'empresa_icao': row['codigo_icao']})
        assert row['realizados'] + row['cancelados'] == row['voos']
        assert row['razao_social'] == db.empresas_aereas.find_one({'_id': row['codigo_icao']})['razao_social']
        assert row['taxa_cancelamento_pct'] == round(row['cancelados'] / row['voos'] * 100, 2)
    assert [r['voos'] for r in rows] == sorted((r['voos'] for r in rows), reverse=True)


def test_empresa_atraso_medio_confere_com_calculo_em_python(api, db):
    row = next(r for r in api.get('/estatisticas/empresas').json() if r['codigo_icao'] == 'AZU')
    atrasos = [d['medidas']['atraso_partida_minutos'] for d in db.voos.find(
        {'empresa_icao': 'AZU', 'medidas.atraso_partida_minutos': {'$ne': None}},
        {'medidas.atraso_partida_minutos': 1})]
    assert row['atraso_medio_minutos'] == pytest.approx(round(sum(atrasos) / len(atrasos), 2))


def test_filtro_de_competencia_restringe_a_agregacao(api):
    rows = api.get('/estatisticas/empresas', params={'competencia': '2026-09'}).json()
    assert sum(r['voos'] for r in rows) == 21364


def test_rotas_usam_lookup_e_ordenam_por_movimento(api, db):
    rows = api.get('/estatisticas/rotas', params={'limite': 5}).json()
    assert len(rows) == 5
    assert [r['voos'] for r in rows] == sorted((r['voos'] for r in rows), reverse=True)
    top = rows[0]
    assert top['voos'] == db.voos.count_documents({'origem_oaci': top['origem_oaci'], 'destino_oaci': top['destino_oaci']})
    origem = db.aerodromos.find_one({'codigo_oaci': top['origem_oaci']})
    destino = db.aerodromos.find_one({'codigo_oaci': top['destino_oaci']})
    assert top['origem_nome'] == origem['nome'] and top['origem_municipio'] == origem['municipio']
    assert top['destino_nome'] == destino['nome'] and top['destino_municipio'] == destino['municipio']


@pytest.mark.parametrize('path', [
    '/estatisticas/empresas?competencia=2026-13',
    '/estatisticas/rotas?limite=0',
    '/estatisticas/rotas?limite=101',
])
def test_parametros_invalidos_retornam_422(api, path):
    assert api.get(path).status_code == 422
