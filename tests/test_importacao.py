import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from scripts.extrair_base import PACOTE, extrair_base
from scripts.importar_dados import PASTA_DADOS, importar_colecao, importar_todos

CONTAGENS = dict(aerodromos=62, empresas_aereas=8, pistas=74, concessoes=19, voos=64805)


def test_carga_completa_e_tipos_bson(db):
    assert {nome: db[nome].count_documents({}) for nome in CONTAGENS} == CONTAGENS
    voo = db.voos.find_one({'horarios.partida_prevista': {'$ne': None}})
    assert isinstance(voo['horarios']['partida_prevista'], datetime)
    assert voo['horarios']['partida_prevista'].utcoffset().total_seconds() == 0
    assert isinstance(voo['referencia'], datetime)
    assert isinstance(voo['numero_assentos'], int)
    assert isinstance(voo['numero_voo'], str)
    assert isinstance(voo['medidas']['desvio_maior_24h'], bool)
    assert isinstance(db.concessoes.find_one({})['aeroportos_recorte_oaci'], list)
    assert isinstance(db.aerodromos.find_one({})['localizacao'], dict)
    for nome in CONTAGENS:
        assert len(db[nome].find_one({})) >= 8


def test_reimportacao_nao_duplica_ou_modifica_documentos_iguais(db):
    resultados = importar_todos(db, lote=777)
    assert sum(r['inseridos'] for r in resultados) == 0
    assert sum(r['modificados'] for r in resultados) == 0
    assert sum(r['encontrados'] for r in resultados) == sum(CONTAGENS.values())
    assert {n: db[n].count_documents({}) for n in CONTAGENS} == CONTAGENS


def test_carga_usa_insert_one_para_um_novo_documento(db):

    doc = {'_id': 'lote-unitario', 'valor': 1}
    result = importar_colecao(db, 'teste_unitario', [doc], 1)
    assert result['inseridos'] == 1
    assert db.teste_unitario.find_one({'_id': doc['_id']})['valor'] == 1


def test_csv_invalido_falha_antes_de_escrever(db, tmp_path):
    path = tmp_path/'aerodromos.csv'
    path.write_text('id;nome\n1;Sem atributos obrigatórios\n', encoding='utf-8')
    before = {n: db[n].count_documents({}) for n in CONTAGENS}
    with pytest.raises(ValueError, match='aerodromos.csv, linha 2'):
        importar_todos(db, tmp_path)
    assert before == {n: db[n].count_documents({}) for n in CONTAGENS}


@pytest.mark.parametrize('lote', [0, -1, 10001])
def test_lote_invalido(db, lote):
    with pytest.raises(ValueError, match='lote'):
        importar_todos(db, lote=lote)


def test_extracao_reproduz_csvs_e_preserva_existentes(tmp_path):
    assert len(extrair_base(PACOTE, tmp_path)) == 5
    for nome in CONTAGENS:
        assert hashlib.sha256((tmp_path/f'{nome}.csv').read_bytes()).digest() == hashlib.sha256((PASTA_DADOS/f'{nome}.csv').read_bytes()).digest()
    marker = tmp_path/'aerodromos.csv'
    marker.write_text('arquivo local preservado', encoding='utf-8')
    extrair_base(PACOTE, tmp_path)
    assert marker.read_text(encoding='utf-8') == 'arquivo local preservado'


def test_origem_horarios_e_cancelados_preservados(db):
    with (PASTA_DADOS/'voos.csv').open(encoding='utf-8-sig', newline='') as stream:
        raw = next(r for r in csv.DictReader(stream, delimiter=';') if r['partida_prevista'])
    doc = db.voos.find_one({'_id': raw['id']})
    assert doc['horarios']['partida_prevista'] == datetime.fromisoformat(raw['partida_prevista']).astimezone(timezone.utc)
    assert db.voos.count_documents({'situacao': 'CANCELADO'}) == 696
    assert db.voos.count_documents({'situacao': 'CANCELADO', 'medidas.atraso_partida_minutos': None}) == 696
    assert db.voos.count_documents({'situacao': 'REALIZADO', 'horarios.partida_prevista': None}) == 568


def test_cnpj_incompleto_nao_e_inventado(db):
    doc = db.concessoes.find_one({'_id': '001-anac-2011-sbsg'})
    assert doc['cnpj'] == '2791406300100'
    assert doc['cnpj_tem_14_digitos'] is False


def test_indice_usado_em_consulta_real(db):
    explanation = db.voos.find({'empresa_icao': 'AZU'}).sort([
        ('horarios.partida_prevista', 1), ('_id', 1)]).limit(20).explain()
    assert 'IXSCAN' in json.dumps(explanation['queryPlanner']['winningPlan'])
