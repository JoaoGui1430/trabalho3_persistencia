from fastapi import APIRouter, Depends, Query
from pymongo.database import Database

from app import agregacoes
from app.database import get_db
from app.schemas import EstatisticaEmpresa, EstatisticaMes, EstatisticaRota

router = APIRouter(prefix='/estatisticas', tags=['Estatísticas'])

COMPETENCIA = Query(None, pattern=r'^\d{4}-(0[1-9]|1[0-2])$', description='Mês no formato AAAA-MM')


@router.get('/empresas', response_model=list[EstatisticaEmpresa], summary='Voos, cancelamentos, atraso médio e assentos por empresa')
def estatisticas_empresas(competencia: str | None = COMPETENCIA, db: Database = Depends(get_db)):
    return list(db.voos.aggregate(agregacoes.por_empresa(competencia)))


@router.get('/meses', response_model=list[EstatisticaMes], summary='Totais mensais de voos')
def estatisticas_meses(db: Database = Depends(get_db)):
    return list(db.voos.aggregate(agregacoes.por_mes()))


@router.get('/rotas', response_model=list[EstatisticaRota], summary='Rotas mais movimentadas, com nomes dos aeródromos')
def estatisticas_rotas(competencia: str | None = COMPETENCIA,
                       limite: int = Query(10, ge=1, le=100), db: Database = Depends(get_db)):
    return list(db.voos.aggregate(agregacoes.por_rota(competencia, limite)))
