from datetime import date
from typing import Generic, Literal, Self, TypeVar

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


class Documento(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    id: str = Field(min_length=1, max_length=150)


class Localizacao(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    altitude_m: float | None = None
    latitude_original: str | None = None
    longitude_original: str | None = None


class Aerodromo(Documento):
    id: str = Field(pattern=r'^\d{1,10}$')
    ciad: str
    codigo_oaci: str = Field(pattern=r'^[A-Z0-9]{4}$')
    nome: str
    municipio: str
    uf: str = Field(pattern=r'^[A-Z]{2}$')
    pais: str
    tipo_uso: str | None
    situacao: str | None
    localizacao: Localizacao
    operacao_diurna: str | None
    operacao_noturna: str | None
    municipio_servido: str | None
    uf_servido: str | None
    classe_rbac_153: str | None
    classe_rbac_107: str | None
    certificacao_operacional: bool | None
    validade_cadastro: date | None
    restricao: str | None


class EmpresaAerea(Documento):
    id: str = Field(pattern=r'^[A-Z]{3}$')
    codigo_icao: str = Field(pattern=r'^[A-Z]{3}$')
    razao_social: str
    estrangeira_fonte: str | None
    servicos: str | None
    endereco: str | None
    cidade: str | None
    uf: str | None
    cep: str | None
    telefone: str | None
    email: str | None
    instrumento_autorizacao: str | None
    data_instrumento: date | None
    situacao: str | None
    data_atualizacao_fonte: date

    @model_validator(mode='after')
    def validar_identificador(self) -> Self:
        if self.id != self.codigo_icao:
            raise ValueError('O id deve ser igual ao código ICAO da empresa.')
        return self


class Pista(Documento):
    id: str = Field(pattern=r'^[a-f0-9]{24}$')
    aerodromo_id: str = Field(pattern=r'^[0-9]{1,10}$')
    pista_id: str = Field(pattern=r'^[0-9]{1,10}$')
    comprimento_m: float = Field(gt=0)
    largura_m: float = Field(gt=0)
    resistencia: str | None
    pavimento: str | None
    codigo_referencia: str | None
    cabeceira_menor_id: str | None
    regra_cabeceira_menor: str | None
    cabeceira_maior_id: str | None
    regra_cabeceira_maior: str | None
    luz_eixo_pista: bool | None
    luz_borda_pista: bool | None
    possui_variantes_cadastro: bool


class Concessao(Documento):
    id: str = Field(pattern=r'^[a-z0-9]+(?:-[a-z0-9]+)*$')
    contrato: str
    objeto: str
    codigos_iata: list[str]
    concessionaria: str

    cnpj: str = Field(pattern=r'^\d{1,14}$')
    cnpj_tem_14_digitos: bool
    data_assinatura: date
    data_eficacia: date
    prazo_anos: int = Field(gt=0)
    aeroportos_oaci: list[str]
    aeroportos_recorte_oaci: list[str] = Field(min_length=1)
    data_atualizacao_fonte: date


class Horarios(BaseModel):
    model_config = ConfigDict(extra='forbid')
    partida_prevista: AwareDatetime | None
    partida_real: AwareDatetime | None
    chegada_prevista: AwareDatetime | None
    chegada_real: AwareDatetime | None


class MedidasVoo(BaseModel):
    model_config = ConfigDict(extra='forbid', allow_inf_nan=False)
    desvio_partida_minutos: int | None
    desvio_chegada_minutos: int | None
    atraso_partida_minutos: int | None = Field(ge=0)
    atraso_chegada_minutos: int | None = Field(ge=0)
    duracao_real_minutos: int | None = Field(ge=0)
    desvio_maior_24h: bool


class Voo(Documento):
    id: str = Field(pattern=r'^[a-f0-9]{24}$')
    empresa_icao: str = Field(pattern=r'^[A-Z]{3}$')
    empresa_nome_vra: str
    numero_voo: str
    codigo_di: str | None
    tipo_linha: Literal['N']
    modelo_equipamento: str | None
    numero_assentos: int = Field(ge=0)
    origem_oaci: str = Field(pattern=r'^[A-Z0-9]{4}$')
    destino_oaci: str = Field(pattern=r'^[A-Z0-9]{4}$')
    origem_id: str = Field(pattern=r'^\d{1,10}$')
    destino_id: str = Field(pattern=r'^\d{1,10}$')
    origem_uf: str
    destino_uf: str
    origem_descricao: str
    destino_descricao: str
    horarios: Horarios
    situacao: Literal['REALIZADO', 'CANCELADO']
    justificativa: str | None
    referencia: date
    competencia: str = Field(pattern=r'^\d{4}-(0[1-9]|1[0-2])$')
    situacao_partida_fonte: str | None
    situacao_chegada_fonte: str | None
    codeshare: str | None
    medidas: MedidasVoo


class MetricasVoos(BaseModel):
    voos: int = Field(ge=0)
    realizados: int = Field(ge=0)
    cancelados: int = Field(ge=0)
    taxa_cancelamento_pct: float = Field(ge=0, le=100)
    atraso_medio_minutos: float | None
    assentos_total: int = Field(ge=0)


class EstatisticaEmpresa(MetricasVoos):
    codigo_icao: str
    razao_social: str


class EstatisticaMes(MetricasVoos):
    competencia: str


class EstatisticaRota(MetricasVoos):
    origem_oaci: str
    origem_nome: str
    origem_municipio: str
    destino_oaci: str
    destino_nome: str
    destino_municipio: str


T = TypeVar('T')


class Pagina(BaseModel, Generic[T]):
    total: int
    pagina: int
    limite: int
    total_paginas: int
    dados: list[T]


MODELOS = dict(aerodromos=Aerodromo, empresas_aereas=EmpresaAerea,
               pistas=Pista, concessoes=Concessao, voos=Voo)


def serializar(documento: dict) -> dict:
    return {'id': str(documento['_id']), **{k: v for k, v in documento.items() if k != '_id'}}
