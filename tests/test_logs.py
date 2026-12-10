import logging

import pytest


@pytest.fixture
def logs(caplog):
    caplog.set_level(logging.INFO, logger='api_aviacao')
    return caplog


def mensagens(logs, nivel=None):
    return [r.getMessage() for r in logs.records if nivel is None or r.levelno == nivel]


def test_requisicao_bem_sucedida_gera_log_info(api, logs):
    assert api.get('/health').status_code == 200
    assert any(m.startswith('GET /health -> 200') for m in mensagens(logs, logging.INFO))


def test_requisicao_com_erro_gera_log_warning(api, logs):
    assert api.get('/pistas/' + '0' * 24).status_code == 404
    assert any(m.startswith('GET /pistas/' + '0' * 24) and '-> 404' in m
               for m in mensagens(logs, logging.WARNING))


def test_escritas_do_crud_geram_log(api, db, logs):
    corpo = dict(id='ZZT', codigo_icao='ZZT', razao_social='Empresa de teste', estrangeira_fonte=None,
                 servicos=None, endereco=None, cidade=None, uf=None, cep=None, telefone=None, email=None,
                 instrumento_autorizacao=None, data_instrumento=None, situacao=None,
                 data_atualizacao_fonte='2026-04-06')
    try:
        assert api.post('/empresas', json=corpo).status_code == 201
        assert api.patch('/empresas/ZZT', json={'situacao': 'ATIVA'}).status_code == 200
        assert api.delete('/empresas/ZZT').status_code == 204
    finally:
        db.empresas_aereas.delete_many({'_id': 'ZZT'})
    info = mensagens(logs, logging.INFO)
    assert 'Inserido empresas_aereas id=ZZT' in info
    assert 'Alterado empresas_aereas id=ZZT campos=[\'situacao\']' in info
    assert 'Removido empresas_aereas id=ZZT' in info


def test_remocao_bloqueada_gera_aviso(api, logs):
    assert api.delete('/empresas/AZU').status_code == 409
    avisos = mensagens(logs, logging.WARNING)
    assert any('Remoção bloqueada: empresas_aereas id=AZU referenciado por voos.empresa_icao' in m for m in avisos)
