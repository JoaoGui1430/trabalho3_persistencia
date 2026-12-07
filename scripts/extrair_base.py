import shutil
import zipfile
from pathlib import Path

from app.config import ROOT
from app.database import COLECOES

PACOTE = ROOT / 'dados/aviacao/base_aviacao_nordeste_2026.zip'
DESTINO = ROOT / 'dados/aviacao/tratados'


def extrair_base(pacote: Path = PACOTE, destino: Path = DESTINO) -> list[str]:
    destino.mkdir(parents=True, exist_ok=True)
    resultados = []
    with zipfile.ZipFile(pacote) as archive:
        for nome in COLECOES:
            arquivo = destino / f'{nome}.csv'
            if arquivo.exists():
                resultados.append(f'Preservado: {arquivo.name}')
                continue

            temporary = arquivo.with_suffix('.csv.tmp')
            with archive.open(f'tratados/{nome}.csv') as source, temporary.open('wb') as output:
                shutil.copyfileobj(source, output)
            temporary.replace(arquivo)
            resultados.append(f'Extraído: {arquivo.name}')
    return resultados


if __name__ == '__main__':
    for mensagem in extrair_base():
        print(mensagem)
