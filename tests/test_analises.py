from scripts.analises import gerar

PNG = b'\x89PNG\r\n\x1a\n'


def test_gera_os_tres_graficos_em_png(db, tmp_path):
    arquivos = gerar(db, tmp_path)
    assert sorted(a.name for a in arquivos) == [
        'atraso_medio_por_empresa.png', 'rotas_mais_movimentadas.png', 'voos_por_mes.png']
    for arquivo in arquivos:
        assert arquivo.read_bytes()[:8] == PNG
        assert arquivo.stat().st_size > 5_000
