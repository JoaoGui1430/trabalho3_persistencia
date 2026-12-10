"""Gera gráficos com as agregações da API.

Uso: python -m scripts.analises
"""
from pathlib import Path

import matplotlib

matplotlib.use('Agg')
import matplotlib.pyplot as plt  # noqa: E402
from pymongo.database import Database  # noqa: E402

from app import agregacoes  # noqa: E402
from app.config import ROOT  # noqa: E402
from app.database import get_db  # noqa: E402

PASTA_GRAFICOS = ROOT / 'docs' / 'graficos'


def gerar(db: Database, pasta: Path = PASTA_GRAFICOS) -> list[Path]:
    pasta.mkdir(parents=True, exist_ok=True)
    return [
        _grafico_meses(db, pasta / 'voos_por_mes.png'),
        _grafico_atraso_empresas(db, pasta / 'atraso_medio_por_empresa.png'),
        _grafico_rotas(db, pasta / 'rotas_mais_movimentadas.png'),
    ]


def _grafico_meses(db: Database, arquivo: Path) -> Path:
    meses = list(db.voos.aggregate(agregacoes.por_mes()))
    fig, ax = plt.subplots(figsize=(8, 4.5))
    barras = ax.bar([m['competencia'] for m in meses], [m['voos'] for m in meses], color='#2f6690')
    ax.bar_label(barras, fmt='%d')
    ax.set_title('Voos nacionais com origem ou destino no Nordeste, por mês')
    ax.set_ylabel('Voos')
    ax.set_ylim(0, max(m['voos'] for m in meses) * 1.12)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)
    return arquivo


def _grafico_atraso_empresas(db: Database, arquivo: Path) -> Path:
    empresas = [e for e in db.voos.aggregate(agregacoes.por_empresa()) if e['atraso_medio_minutos'] is not None]
    empresas.sort(key=lambda e: e['atraso_medio_minutos'])
    fig, ax = plt.subplots(figsize=(8, 4.5))
    rotulos = [f"{e['codigo_icao']} ({e['realizados']} realizados)" for e in empresas]
    barras = ax.barh(rotulos, [e['atraso_medio_minutos'] for e in empresas], color='#c8553d')
    ax.bar_label(barras, fmt='%.1f min')
    ax.set_title('Atraso médio de partida por empresa (voos realizados)')
    ax.set_xlabel('Minutos')
    ax.set_xlim(0, max(e['atraso_medio_minutos'] for e in empresas) * 1.15)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)
    return arquivo


def _grafico_rotas(db: Database, arquivo: Path) -> Path:
    rotas = list(db.voos.aggregate(agregacoes.por_rota(limite=10)))
    rotulos = [f"{r['origem_oaci']} → {r['destino_oaci']}" for r in reversed(rotas)]
    fig, ax = plt.subplots(figsize=(8, 5))
    barras = ax.barh(rotulos, [r['voos'] for r in reversed(rotas)], color='#3c8d5a')
    ax.bar_label(barras)
    ax.set_title('Dez rotas mais movimentadas (voos registrados)')
    ax.set_xlabel('Voos')
    ax.set_xlim(0, max(r['voos'] for r in rotas) * 1.12)
    fig.tight_layout()
    fig.savefig(arquivo, dpi=120)
    plt.close(fig)
    return arquivo


if __name__ == '__main__':
    for caminho in gerar(get_db()):
        print(caminho)
