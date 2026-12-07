from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from decimal import Decimal
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'dados/aviacao/originais'
OUT = ROOT / 'dados/aviacao/tratados'
REPORT = ROOT / 'dados/aviacao/relatorios'
NE = {'AL', 'BA', 'CE', 'MA', 'PB', 'PE', 'PI', 'RN', 'SE'}
MONTHS = ('2026_08', '2026_09', '2026_10')
BRASILIA = timezone(timedelta(hours=-3))
ANAC = 'https://sistemas.anac.gov.br/dadosabertos/'
SOURCES = {
    'aerodromos.csv': ANAC + quote('Aerodromos/Aeródromos Públicos/Características Gerais/pda_aerodromos_publicos_caracteristicas_gerais.csv'),
    'pistas.csv': ANAC + quote('Aerodromos/Aeródromos Públicos/Pistas de Pouso e Decolagem/pda_aerodromos_publicos_pistas_pouso_decolagem.csv'),
    'empresas_aereas.csv': ANAC + quote('Operador Aéreo/Empresas Aereas Nacionais/pda_empresas_aereas_nacionais.csv'),
    'concessoes.csv': ANAC + quote('Certificação e Outorga/Dados Gerais das Concessoes de Aeroportos/Concessoes_Aeroportos.csv'),
    **{f'voos_{m}.csv': f'https://siros.anac.gov.br/siros/registros/diversos/vra/2026/VRA_{m}.csv' for m in MONTHS},
}
MISSING = {'', '.', '..', 'n/i', 'n/a', 'null', 'none'}
AUDIT: list[dict] = []
STATS: dict[str, dict] = {}
SCHEMA: list[dict] = []


def text(value):
    if value is None:
        return None
    value = unicodedata.normalize('NFC', str(value)).replace('\u200b', '')
    value = re.sub(r'\s+', ' ', value).strip()
    return None if value.casefold() in MISSING else value


def issue(base, row, field, value, reason):
    AUDIT.append(dict(base=base, linha_origem=row, campo=field,
                      valor_original=value, motivo=reason))


def number(value):
    value = text(value)
    if value is None:
        return None
    result = Decimal(value.replace(',', '.'))
    if not result.is_finite():
        raise ValueError(f'Número não finito: {value}')
    return int(result) if result == result.to_integral_value() else float(result)


def boolean(value):
    value = text(value)
    if value is None:
        return None
    return {'1': True, '0': False, 'sim': True, 'não': False, 'nao': False}[value.casefold()]


def date(value, fmt, *, clock=False, base='', row=0, field=''):
    value = text(value)
    if value is None:
        return None
    try:
        parsed = datetime.strptime(value, fmt)
        return parsed.replace(tzinfo=BRASILIA).isoformat(timespec='seconds') if clock else parsed.date().isoformat()
    except ValueError:
        issue(base, row, field, value, 'Data inválida; saída vazia, original preservado')
        return None


def digest(value):
    payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(payload.encode()).hexdigest()[:24]


def rows(name, delimiter=';'):
    with (RAW / name).open(encoding='utf-8-sig', newline='') as stream:
        lines = (line for line in stream if line.strip() and not line.startswith('Atualizado em:'))
        reader = csv.DictReader(lines, delimiter=delimiter)
        for i, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f'{name}, registro {i}: quantidade de colunas incorreta')
            yield i, row


def source_updated(name):
    with (RAW / name).open(encoding='utf-8-sig') as stream:
        first = stream.readline().strip()
    return first.removeprefix('Atualizado em: ').strip() if first.startswith('Atualizado em:') else None


def unique(name, input_rows):
    seen = set()
    total = duplicates = 0
    output = []
    for i, row in input_rows:
        total += 1
        signature = tuple(sorted(row.items()))
        if signature in seen:
            duplicates += 1
            continue
        seen.add(signature)
        output.append((i, row))
    STATS[name] = {'registros_originais': total, 'duplicatas_exatas_removidas': duplicates,
                   'registros_unicos_antes_recorte': len(output)}
    return output


def coordinate(value, base, row, field):
    value = text(value)
    if not value:
        return None
    match = re.fullmatch(r'(\d+)°(\d+)\s*[\'’](\d+(?:[,.]\d+)?)"?([NSEW])', value)
    if not match:
        issue(base, row, field, value, 'Coordenada não convertida; texto original mantido')
        return None
    degrees, minutes, seconds, hemisphere = match.groups()
    minutes, seconds = int(minutes), float(seconds.replace(',', '.'))
    result = int(degrees) + minutes / 60 + seconds / 3600
    limit = 90 if field == 'latitude' else 180
    if minutes >= 60 or seconds >= 60 or result > limit:
        issue(base, row, field, value, 'Coordenada fora dos limites')
        return None
    return round(result * (-1 if hemisphere in 'SW' else 1), 7)


def write_csv(name, data):
    if not data:
        raise ValueError(f'Coleção vazia: {name}')
    fields = list(data[0])
    if len(fields) < 8:
        raise ValueError(f'{name} tem menos de oito atributos')
    if any(list(row) != fields for row in data):
        raise ValueError(f'Colunas inconsistentes em {name}')
    keys = [row['id'] for row in data]
    if len(set(keys)) != len(keys):
        raise ValueError(f'IDs duplicados em {name}')
    path = OUT / f'{name}.csv'
    def encode(v):
        if isinstance(v, (list, dict, bool)):
            return json.dumps(v, ensure_ascii=False, separators=(',', ':'))
        return '' if v is None else v
    with path.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, delimiter=';', lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: encode(v) for k, v in row.items()} for row in data)
    for field in fields:
        values = [r[field] for r in data if r[field] is not None]
        kind = ('data_hora_iso_com_fuso' if values and isinstance(values[0], str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-03:00', values[0]) else
                'data_iso' if values and isinstance(values[0], str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', values[0]) else
                'booleano' if values and isinstance(values[0], bool) else
                'lista_json' if values and isinstance(values[0], list) else
                'numero' if values and isinstance(values[0], (int, float)) else 'texto')
        SCHEMA.append(dict(colecao=name, campo=field, tipo_csv=kind,
                           ausentes=sum(r[field] is None for r in data)))
    STATS.setdefault(name, {}).update(registros_tratados=len(data), atributos=len(fields),
                                      bytes_csv=path.stat().st_size)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    airports = []
    for i, r in unique('aerodromos', rows('aerodromos.csv', ',')):
        a = dict(id=str(number(r['Id do Aeródromo'])), ciad=text(r['CIAD']),
                 codigo_oaci=text(r['Código OACI']), nome=text(r['Nome']),
                 municipio=text(r['Município']), uf=text(r['UF']), pais=text(r['País']),
                 tipo_uso=text(r['Tipo de Uso']), situacao=text(r['Situação']),
                 latitude=coordinate(r['Latitude'], 'aerodromos', i, 'latitude'),
                 longitude=coordinate(r['Longitude'], 'aerodromos', i, 'longitude'),
                 latitude_original=text(r['Latitude']), longitude_original=text(r['Longitude']),
                 altitude_m=number(r['Altitude'].replace('m', '').strip()),
                 operacao_diurna=text(r['Operação Diurna']), operacao_noturna=text(r['Operação Noturna']),
                 municipio_servido=text(r['Município Servido']), uf_servido=text(r['UF Servido']),
                 classe_rbac_153=text(r['Classe RBAC 153']), classe_rbac_107=text(r['Classe RBAC 107']),
                 certificacao_operacional=boolean(r['Certificação Operacional']),
                 validade_cadastro=date(r['Validade do Cadastro'], '%d/%m/%Y', base='aerodromos', row=i, field='validade_cadastro'),
                 restricao=text(r['Restrição']))
        airports.append(a)
    by_oaci = {a['codigo_oaci']: a for a in airports if a['codigo_oaci']}
    if len(by_oaci) != sum(bool(a['codigo_oaci']) for a in airports):
        raise ValueError('Código OACI ambíguo no cadastro')

    flights = []
    month_counts = {}
    for month in MONTHS:
        filename = f'voos_{month}.csv'
        original_count = selected_count = 0
        signatures = set()
        duplicates = 0
        for i, r in rows(filename):
            original_count += 1
            origin = text(r['Sigla ICAO Aeroporto Origem'])
            destination = text(r['Sigla ICAO Aeroporto Destino'])
            ao, ad = by_oaci.get(origin), by_oaci.get(destination)
            def uf(airport, description):
                match = re.search(r' - ([A-Z]{2}) - BRASIL$', description)
                return airport['uf'] if airport else match.group(1) if match else None
            uf_o = uf(ao, r['Descrição Aeroporto Origem'])
            uf_d = uf(ad, r['Descrição Aeroporto Destino'])
            if r['Código Tipo Linha'] != 'N' or not (uf_o in NE or uf_d in NE):
                continue
            normalized = {k: text(v) for k, v in r.items()}
            signature = digest(normalized)
            if signature in signatures:
                duplicates += 1
                continue
            signatures.add(signature)
            selected_count += 1
            parsed = {}
            for raw, field in [('Partida Prevista', 'partida_prevista'), ('Partida Real', 'partida_real'),
                               ('Chegada Prevista', 'chegada_prevista'), ('Chegada Real', 'chegada_real')]:
                parsed[field] = date(r[raw], '%d/%m/%Y %H:%M', clock=True, base=filename, row=i, field=field)
            status = text(r['Situação Voo'])
            def minutes(start, end, duration=False):
                if status != 'REALIZADO' or not parsed[start] or not parsed[end]:
                    return None
                result = int((datetime.fromisoformat(parsed[end]) - datetime.fromisoformat(parsed[start])).total_seconds() / 60)
                if duration and result < 0:
                    issue(filename, i, 'duracao_real_minutos', result, 'Chegada anterior à partida; duração não calculada')
                    return None
                return result
            departure = minutes('partida_prevista', 'partida_real')
            arrival = minutes('chegada_prevista', 'chegada_real')
            duration = minutes('partida_real', 'chegada_real', True)
            exceptional = any(v is not None and abs(v) > 1440 for v in (departure, arrival))
            if exceptional:
                issue(filename, i, 'desvio_horario', f'{departure}/{arrival}', 'Desvio maior que 24h preservado, sem correção automática')
            flights.append(dict(id=signature, empresa_icao=text(r['Sigla ICAO Empresa Aérea']),
                empresa_nome_vra=text(r['Empresa Aérea']), numero_voo=text(r['Número Voo']),
                codigo_di=text(r['Código DI']), tipo_linha=text(r['Código Tipo Linha']),
                modelo_equipamento=text(r['Modelo Equipamento']), numero_assentos=number(r['Número de Assentos']),
                origem_oaci=origin, destino_oaci=destination, origem_id=ao['id'] if ao else None,
                destino_id=ad['id'] if ad else None, origem_uf=uf_o, destino_uf=uf_d,
                origem_descricao=text(r['Descrição Aeroporto Origem']), destino_descricao=text(r['Descrição Aeroporto Destino']),
                **parsed, situacao=status, justificativa=text(r['Justificativa']),
                referencia=date(r['Referência'], '%d/%m/%Y %H:%M:%S', base=filename, row=i, field='referencia'),
                competencia=month.replace('_', '-'), situacao_partida_fonte=text(r['Situação Partida']),
                situacao_chegada_fonte=text(r['Situação Chegada']), codeshare=text(r['Codeshare']),
                desvio_partida_minutos=departure, desvio_chegada_minutos=arrival,
                atraso_partida_minutos=max(0, departure) if departure is not None else None,
                atraso_chegada_minutos=max(0, arrival) if arrival is not None else None,
                duracao_real_minutos=duration, desvio_maior_24h=exceptional))
        month_counts[month] = dict(originais=original_count, selecionados=selected_count, duplicatas_exatas_removidas=duplicates)
    STATS['voos'] = dict(registros_originais=sum(m['originais'] for m in month_counts.values()),
                        por_mes=month_counts, duplicatas_exatas_removidas=sum(m['duplicatas_exatas_removidas'] for m in month_counts.values()))
    airport_codes = {f[k] for f in flights for k in ('origem_oaci', 'destino_oaci')}
    airports = [a for a in airports if a['codigo_oaci'] in airport_codes]
    airport_ids = {a['id'] for a in airports}
    company_codes = {f['empresa_icao'] for f in flights}

    companies = []
    for i, r in unique('empresas_aereas', rows('empresas_aereas.csv')):
        if text(r['ICAO']) not in company_codes:
            continue
        companies.append(dict(id=text(r['ICAO']), codigo_icao=text(r['ICAO']),
            razao_social=text(r['Razao']), estrangeira_fonte=text(r['Estrangeira']),
            servicos=text(r['Servico']), endereco=text(r['Endereco']), cidade=text(r['Cidade']),
            uf=text(r['UF']), cep=text(r['CEP']), telefone=text(r['Telefone']), email=text(r['Email']),
            instrumento_autorizacao=text(r['Instrumento']),
            data_instrumento=date(r['Data'], '%m/%d/%Y %I:%M:%S %p', base='empresas_aereas', row=i, field='data_instrumento'),
            situacao=text(r['Ativa']), data_atualizacao_fonte=source_updated('empresas_aereas.csv')))


    fields = ['grupo_fonte', 'conjunto_fonte', 'aerodromo_id', 'pista_id', 'comprimento_m',
        'largura_m', 'resistencia', 'pavimento', 'codigo_referencia', 'cabeceira_menor_id',
        'regra_cabeceira_menor', 'cabeceira_maior_id', 'regra_cabeceira_maior',
        'luz_eixo_pista', 'luz_borda_pista']
    with (RAW / 'pistas.csv').open(encoding='utf-8-sig', newline='') as stream:
        def iter_tracks():
            for i, raw in enumerate(csv.reader(stream), 1):
                if len(raw) != len(fields):
                    raise ValueError(f'pistas.csv linha {i}: esperado 15 campos')
                yield i, dict(zip(fields, raw))
        original_tracks = unique('pistas', iter_tracks())
    tracks = []
    for i, r in original_tracks:
        aid = str(number(r['aerodromo_id']))
        if aid not in airport_ids:
            continue
        tracks.append(dict(id=digest(r), aerodromo_id=aid, pista_id=str(number(r['pista_id'])),
            comprimento_m=number(r['comprimento_m']), largura_m=number(r['largura_m']),
            resistencia=text(r['resistencia']), pavimento=text(r['pavimento']),
            codigo_referencia=text(r['codigo_referencia']), cabeceira_menor_id=str(number(r['cabeceira_menor_id'])) if text(r['cabeceira_menor_id']) else None,
            regra_cabeceira_menor=text(r['regra_cabeceira_menor']),
            cabeceira_maior_id=str(number(r['cabeceira_maior_id'])) if text(r['cabeceira_maior_id']) else None,
            regra_cabeceira_maior=text(r['regra_cabeceira_maior']),
            luz_eixo_pista=boolean(r['luz_eixo_pista']), luz_borda_pista=boolean(r['luz_borda_pista'])))
    variants = Counter((t['aerodromo_id'], t['pista_id']) for t in tracks)
    for t in tracks:
        t['possui_variantes_cadastro'] = variants[t['aerodromo_id'], t['pista_id']] > 1
    STATS['pistas']['chaves_com_variantes'] = sum(v > 1 for v in variants.values())
    STATS['pistas']['pistas_distintas'] = len(variants)

    concessions = []
    for i, r in unique('concessoes', rows('concessoes.csv')):

        codes = sorted(set(re.findall(r'SB[A-Z]{2}', r['CONTRATO_CONCESSAO'] + ' ' + r['OBJETO'])))
        linked = sorted(set(codes) & airport_codes)
        if not linked:
            continue
        concessions.append(dict(id=text(r['CONTRATO_CONCESSAO']), contrato=text(r['CONTRATO_CONCESSAO']),
            objeto=text(r['OBJETO']), codigos_iata=re.findall(r'\b[A-Z]{3}\b', r['SIGLA_IATA']),
            concessionaria=text(r['NOME_CONCESSIONARIA']), cnpj=re.sub(r'\D', '', r['CNPJ']),
            data_assinatura=date(r['DATA_ASSINATURA'], '%Y-%m-%d %H:%M:%S', base='concessoes', row=i, field='data_assinatura'),
            data_eficacia=date(r['DATA_EFICACIA'], '%Y-%m-%d %H:%M:%S', base='concessoes', row=i, field='data_eficacia'),
            prazo_anos=number(r['PRAZO_CONCESSAO']), aeroportos_oaci=codes,
            aeroportos_recorte_oaci=linked, data_atualizacao_fonte=source_updated('concessoes.csv')))

    known_companies = {c['codigo_icao'] for c in companies}
    missing_airports = sorted(airport_codes - by_oaci.keys())
    missing_companies = sorted(company_codes - known_companies)
    for f in flights:
        if f['empresa_icao'] not in known_companies or not f['origem_id'] or not f['destino_id']:
            issue('voos', f['id'], 'relacionamento', f['empresa_icao'], 'Referência sem cadastro; voo mantido')

    datasets = dict(aerodromos=airports, pistas=tracks, empresas_aereas=companies,
                    voos=flights, concessoes=concessions)
    for name, records in datasets.items():
        records.sort(key=lambda r: r['id'])
        write_csv(name, records)
    checks = dict(aeroportos_sem_cadastro=missing_airports, empresas_sem_cadastro=missing_companies,
        pistas_sem_aerodromo=sum(t['aerodromo_id'] not in airport_ids for t in tracks),
        voos_sem_origem=sum(f['origem_id'] is None for f in flights),
        voos_sem_destino=sum(f['destino_id'] is None for f in flights),
        voos_sem_empresa=sum(f['empresa_icao'] not in known_companies for f in flights))
    summary = dict(recorte='Tipo de linha N; origem ou destino no Nordeste; agosto a outubro de 2026',
        horario='Horário de Brasília, UTC-03:00, conforme metadados VRA', colecoes=STATS,
        relacionamentos=checks, problemas_por_motivo=dict(Counter(x['motivo'] for x in AUDIT)),
        voos_por_situacao=dict(Counter(f['situacao'] for f in flights)),
        cobertura_horarios=dict(
            realizados_com_previsao=sum(f['situacao']=='REALIZADO' and f['partida_prevista'] is not None for f in flights),
            realizados_sem_previsao=sum(f['situacao']=='REALIZADO' and f['partida_prevista'] is None for f in flights),
            registros_com_desvio_partida=sum(f['desvio_partida_minutos'] is not None for f in flights),
            registros_com_duracao=sum(f['duracao_real_minutos'] is not None for f in flights)),
        total_registros=sum(len(r) for r in datasets.values()),
        bytes_tratados=sum((OUT / f'{name}.csv').stat().st_size for name in datasets))
    (REPORT / 'limpeza.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    for name, data, fields in [('ocorrencias_limpeza', AUDIT, ['base','linha_origem','campo','valor_original','motivo']),
                               ('dicionario', SCHEMA, ['colecao','campo','tipo_csv','ausentes'])]:
        with (REPORT / f'{name}.csv').open('w',encoding='utf-8-sig',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=fields,delimiter=';'); writer.writeheader();writer.writerows(data)
    manifest = []
    for name, url in SOURCES.items():
        path=RAW/name
        manifest.append(dict(arquivo=path.relative_to(ROOT).as_posix(),url=url,bytes=path.stat().st_size,
                             sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (REPORT/'fontes.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    reference_path = REPORT/'referencia_professor.json'
    if reference_path.exists():
        reference=json.loads(reference_path.read_text(encoding='utf-8'))
        base_records=sum(c['registros'] for r in reference for c in r['csv'])
        base_bytes=sum(c['bytes_csv'] for r in reference for c in r['csv'])
        summary['comparacao_professor']=dict(registros_professor=base_records, bytes_csv_professor=base_bytes,
            registros_aviacao=summary['total_registros'], bytes_csv_aviacao=summary['bytes_tratados'])
        (REPORT/'limpeza.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
