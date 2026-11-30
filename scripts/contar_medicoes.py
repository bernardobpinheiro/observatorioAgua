"""Imprime a contagem de linhas em data/processed/medicoes.parquet (0 se
o arquivo ainda não existir). Rodado pelo GitHub Actions *antes* da
coleta do dia, pra ter a contagem "anterior" que scripts/validar_coleta.py
usa como referência.
"""
from pathlib import Path

import duckdb

if __name__ == "__main__":
    caminho = Path("data/processed/medicoes.parquet")
    if not caminho.exists():
        print(0)
    else:
        con = duckdb.connect()
        print(con.sql(f"SELECT count(*) FROM '{caminho}'").fetchall()[0][0])
