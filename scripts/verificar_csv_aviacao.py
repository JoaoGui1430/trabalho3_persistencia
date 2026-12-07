import csv
import hashlib
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'dados/aviacao/tratados'
RAW = ROOT / 'dados/aviacao/originais'
REPORT = ROOT / 'dados/aviacao/relatorios'
NE = {'AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE'}


def read(path, delimiter=';'):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream, delimiter=delimiter))


def main():
    datasets = {name: read(OUT / f'{name}.csv') for name in
                ('aerodromos', 'pistas', 'empresas_aereas', 'voos', 'concessoes')}
    for name, rows in datasets.items():
        assert rows and len(rows[0]) >= 8, name
        assert len({r['id'] for r in rows}) == len(rows), f'IDs repetidos em {name}'
        assert all(None not in r and all(v is not None for v in r.values()) for r in rows), name
    airports = {r['id']: r for r in datasets['aerodromos']}
    companies = {r['codigo_icao'] for r in datasets['empresas_aereas']}
    airport_codes = {r['codigo_oaci'] for r in airports.values()}
    for p in datasets['pistas']:
        assert p['aerodromo_id'] in airports
        assert float(p['comprimento_m']) > 0 and float(p['largura_m']) > 0
    for c in datasets['concessoes']:
        assert set(json.loads(c['aeroportos_recorte_oaci'])) <= airport_codes
        assert datetime.fromisoformat(c['data_eficacia']) >= datetime.fromisoformat(c['data_assinatura'])

    actual_signatures = Counter()
    for v in datasets['voos']:
        origin, destination = airports[v['origem_id']], airports[v['destino_id']]
        assert v['empresa_icao'] in companies
        assert origin['codigo_oaci'] == v['origem_oaci']
        assert destination['codigo_oaci'] == v['destino_oaci']
        assert origin['uf'] in NE or destination['uf'] in NE
        assert v['tipo_linha'] == 'N'
        assert v['competencia'] in ('2026-08', '2026-09', '2026-10')
        for side in ('partida', 'chegada'):
            forecast, real = v[f'{side}_prevista'], v[f'{side}_real']
            desvio, atraso = v[f'desvio_{side}_minutos'], v[f'atraso_{side}_minutos']
            if v['situacao'] == 'REALIZADO' and forecast and real:
                difference = (datetime.fromisoformat(real) - datetime.fromisoformat(forecast)).total_seconds()/60
                assert float(desvio) == difference
                assert float(atraso) == max(0, difference)
            else:
                assert desvio == atraso == ''
        if v['situacao'] == 'CANCELADO':
            assert v['duracao_real_minutos'] == ''
        else:
            minutes = (datetime.fromisoformat(v['chegada_real']) - datetime.fromisoformat(v['partida_real'])).total_seconds()/60
            assert float(v['duracao_real_minutos']) == minutes
        planned = datetime.fromisoformat(v['partida_prevista']).strftime('%d/%m/%Y %H:%M') if v['partida_prevista'] else ''
        real = datetime.fromisoformat(v['partida_real']).strftime('%d/%m/%Y %H:%M') if v['partida_real'] else ''
        actual_signatures[(v['competencia'], v['empresa_icao'], v['numero_voo'], v['codigo_di'],
                           v['origem_oaci'], v['destino_oaci'], planned, real, v['situacao'])] += 1

    expected_signatures = Counter()
    for month in ('2026_08', '2026_09', '2026_10'):
        for r in read(RAW/f'voos_{month}.csv'):
            if r['Código Tipo Linha'] != 'N':
                continue
            origin, destination = r['Sigla ICAO Aeroporto Origem'], r['Sigla ICAO Aeroporto Destino']

            linked_ne = any(f' - {state} - BRASIL' in r[field]
                            for state in NE for field in ('Descrição Aeroporto Origem', 'Descrição Aeroporto Destino'))
            if linked_ne:
                expected_signatures[(month.replace('_','-'), r['Sigla ICAO Empresa Aérea'],
                    r['Número Voo'], r['Código DI'], origin, destination,
                    r['Partida Prevista'], r['Partida Real'], r['Situação Voo'])] += 1
    assert expected_signatures == actual_signatures, 'Recorte diverge do VRA original'
    for source in json.loads((REPORT/'fontes.json').read_text(encoding='utf-8')):
        path = ROOT / source['arquivo']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256'], path
    result = dict(status='aprovado', colecoes=5, registros=sum(map(len,datasets.values())),
        voos_reconciliados_com_originais=sum(actual_signatures.values()),
        chaves_e_calculos_conferidos=True, sha256_originais_conferidos=True)
    (REPORT/'verificacao.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
