import logging
import time

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError, PyMongoError

from app.database import COLECOES, get_db
from app.routers import cadastros, estatisticas, recursos, voos

logging.basicConfig(level=logging.INFO, format='%(levelname)s %(name)s: %(message)s')
logger = logging.getLogger('api_aviacao')

app = FastAPI(title='API de Aviação - Nordeste', version='0.1.0',
    description='Voos nacionais ligados ao Nordeste, agosto a outubro de 2026.')
app.include_router(voos.router)
app.include_router(recursos.router)
app.include_router(estatisticas.router)
for _cadastro in cadastros.CADASTROS:
    app.include_router(cadastros.montar(_cadastro))


@app.middleware('http')
async def registrar_requisicao(request: Request, call_next):
    inicio = time.perf_counter()
    rota = request.url.path + (f'?{request.url.query}' if request.url.query else '')
    try:
        response = await call_next(request)
    except Exception:
        logger.exception('%s %s -> erro interno', request.method, rota)
        raise
    duracao_ms = (time.perf_counter() - inicio) * 1000
    nivel = logging.WARNING if response.status_code >= 400 else logging.INFO
    logger.log(nivel, '%s %s -> %s (%.1f ms)', request.method, rota, response.status_code, duracao_ms)
    return response


@app.exception_handler(PyMongoError)
async def erro_banco(request: Request, exc: PyMongoError):
    logger.error('Falha MongoDB em %s %s (%s)', request.method, request.url.path, type(exc).__name__)
    return JSONResponse(status_code=503, content={'detail': 'MongoDB indisponível. Confira o serviço e as variáveis do .env.'})


@app.exception_handler(DuplicateKeyError)
async def erro_duplicidade(request: Request, exc: DuplicateKeyError):
    return JSONResponse(status_code=409, content={'detail': 'Já existe registro com estes dados únicos.'})


@app.get('/', tags=['Sistema'])
def inicio():
    return dict(mensagem='API de Aviação - Nordeste', versao='0.1.0', documentacao='/docs',
                periodo=['2026-08', '2026-09', '2026-10'], colecoes=list(COLECOES),
                fonte='https://siros.anac.gov.br/siros/registros/diversos/vra/2026/')


@app.get('/health', tags=['Sistema'])
def health(db: Database = Depends(get_db)):
    db.command('ping')
    return {'status': 'ok', 'mongodb': 'conectado'}
