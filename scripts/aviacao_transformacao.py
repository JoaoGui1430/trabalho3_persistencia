import csv
import json
import math
import re
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from app.schemas import MODELOS

NUMEROS = set('latitude longitude altitude_m comprimento_m largura_m prazo_anos numero_assentos desvio_partida_minutos desvio_chegada_minutos atraso_partida_minutos atraso_chegada_minutos duracao_real_minutos'.split())
BOOLEANOS = set('certificacao_operacional luz_eixo_pista luz_borda_pista possui_variantes_cadastro desvio_maior_24h'.split())
LISTAS = {'codigos_iata', 'aeroportos_oaci', 'aeroportos_recorte_oaci'}
DATAS = set('validade_cadastro data_instrumento data_atualizacao_fonte data_assinatura data_eficacia referencia'.split())
HORARIOS = ('partida_prevista', 'partida_real', 'chegada_prevista', 'chegada_real')
LOCALIZACAO = ('latitude', 'longitude', 'altitude_m', 'latitude_original', 'longitude_original')
MEDIDAS = ('desvio_partida_minutos', 'desvio_chegada_minutos', 'atraso_partida_minutos',
           'atraso_chegada_minutos', 'duracao_real_minutos', 'desvio_maior_24h')


def converter(campo: str, valor: str):
    if valor == '':
        return None
    if campo in BOOLEANOS:
        if valor not in ('true', 'false'):
            raise ValueError(f'{campo}: booleano deve ser true ou false')
        return valor == 'true'
    if campo in LISTAS:
        result = json.loads(valor)
        if not isinstance(result, list) or not all(isinstance(item, str) for item in result):
            raise ValueError(f'{campo}: esperado array JSON de textos')
        return result
    if campo in HORARIOS:
        return datetime.fromisoformat(valor)
    if campo in DATAS:
        return date.fromisoformat(valor)
    if campo in NUMEROS:
        result = float(valor)
        if not math.isfinite(result):
            raise ValueError(f'{campo}: número deve ser finito')
        return int(result) if result.is_integer() else result
    return valor


def id_concessao(contrato: str) -> str:
    plain = unicodedata.normalize('NFKD', contrato).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', plain).strip('-')


def para_bson(value):
    if isinstance(value, datetime):
        return value.astimezone(timezone.utc)
    if isinstance(value, date):
        return datetime(value.year, value.month, value.day, tzinfo=timezone.utc)
    if isinstance(value, dict):
        return {k: para_bson(v) for k, v in value.items()}
    if isinstance(value, list):
        return [para_bson(v) for v in value]
    return value


def transformar(colecao: str, linha: dict) -> dict:
    dados = {campo: converter(campo, valor) for campo, valor in linha.items()}
    if colecao == 'aerodromos':
        dados['localizacao'] = {campo: dados.pop(campo) for campo in LOCALIZACAO}
    elif colecao == 'voos':
        dados['horarios'] = {campo: dados.pop(campo) for campo in HORARIOS}
        dados['medidas'] = {campo: dados.pop(campo) for campo in MEDIDAS}
    elif colecao == 'concessoes':
        dados['id'] = id_concessao(dados['contrato'])
        dados['cnpj_tem_14_digitos'] = len(dados['cnpj']) == 14
    documento = MODELOS[colecao].model_validate(dados).model_dump()
    identificador = documento.pop('id')


    return {'_id': identificador, **para_bson(documento)}


def ler_documentos(colecao: str, arquivo: Path):
    with arquivo.open(encoding='utf-8-sig', newline='') as stream:
        leitor = csv.DictReader(stream, delimiter=';')
        if not leitor.fieldnames or len(leitor.fieldnames) != len(set(leitor.fieldnames)):
            raise ValueError(f'{arquivo.name}: cabeçalho ausente ou repetido')
        if 'id' not in leitor.fieldnames:
            raise ValueError(f'{arquivo.name}: coluna id ausente')
        for linha in leitor:
            try:
                if None in linha or any(v is None for v in linha.values()):
                    raise ValueError('Quantidade de colunas divergente do cabeçalho')
                yield transformar(colecao, linha)
            except (ValueError, TypeError, KeyError) as exc:
                raise ValueError(f'{arquivo.name}, linha {leitor.line_num}: {exc}') from exc
