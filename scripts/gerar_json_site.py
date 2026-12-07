"""Gera os JSONs estáticos em site/public/dados/ a partir de
data/processed/. Rodar depois de scripts/processar_dados.py.
"""
import json
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from processamento import exportar  # noqa: E402

SAIDA = Path("site/public/dados")

if __name__ == "__main__":
    con = duckdb.connect()
    con.sql("CREATE VIEW medicoes AS SELECT * FROM 'data/processed/medicoes.parquet'")
    con.sql("CREATE VIEW acudes AS SELECT * FROM 'data/processed/acudes.parquet'")

    SAIDA.mkdir(parents=True, exist_ok=True)
    situacao = exportar.gerar_situacao_atual(con)
    (SAIDA / "situacao-atual.json").write_text(
        json.dumps(situacao, ensure_ascii=False), encoding="utf-8"
    )
    print(f"situacao-atual.json: {len(situacao['acudes'])} açudes")

    pasta_acudes = SAIDA / "acudes"
    pasta_acudes.mkdir(exist_ok=True)
    ids = [a["id"] for a in situacao["acudes"]]
    for acude_id in ids:
        dados = exportar.gerar_acude(con, acude_id)
        (pasta_acudes / f"{acude_id}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8"
        )
    print(f"acudes/: {len(ids)} arquivos ({len(ids)} açudes com série completa)")

    bacias = exportar.gerar_bacias(con)
    (SAIDA / "bacias.json").write_text(json.dumps(bacias, ensure_ascii=False), encoding="utf-8")
    print(f"bacias.json: {len(bacias['bacias'])} bacias")

    pasta_bacias = SAIDA / "bacias"
    pasta_bacias.mkdir(exist_ok=True)
    nomes_bacias = [b["bacia"] for b in bacias["bacias"]]
    for nome in nomes_bacias:
        dados = exportar.gerar_bacia_serie(con, nome)
        # Nome do arquivo = o nome da bacia tal qual (acentos, espaço).
        # O site busca com encodeURIComponent(nome) — é a URL que fica
        # codificada, o arquivo em disco continua com o nome real; o
        # servidor decodifica a URL antes de procurar o arquivo.
        (pasta_bacias / f"{nome}.json").write_text(
            json.dumps(dados, ensure_ascii=False), encoding="utf-8"
        )
    print(f"bacias/: {len(nomes_bacias)} arquivos (série histórica completa)")
