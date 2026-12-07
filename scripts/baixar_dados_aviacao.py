from concurrent.futures import ThreadPoolExecutor
from urllib.request import urlopen
if __package__:
    from .preparar_csv_aviacao import RAW, SOURCES
else:
    from preparar_csv_aviacao import RAW, SOURCES


def baixar(item):
    name, url = item
    path = RAW / name
    if path.exists() and path.stat().st_size:
        return f'Preservado: {name}'
    temporary = path.with_suffix('.csv.download')
    with urlopen(url, timeout=60) as response, temporary.open('wb') as output:
        while block := response.read(1024 * 1024):
            output.write(block)
    temporary.replace(path)
    return f'Baixado: {name} ({path.stat().st_size} bytes)'


if __name__ == '__main__':
    RAW.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as executor:
        for message in executor.map(baixar, SOURCES.items()):
            print(message)
