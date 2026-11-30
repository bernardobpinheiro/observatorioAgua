"""Calcula o conjunto fixo de açudes (processamento/conjunto_fixo.py) contra
os dados reais e salva em data/processed/conjunto_fixo_acudes.json.
"""
import json
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from processamento.conjunto_fixo import calcular_conjunto_fixo  # noqa: E402

SAIDA = Path("data/processed/conjunto_fixo_acudes.json")

if __name__ == "__main__":
    con = duckdb.connect()
    con.sql("CREATE VIEW medicoes AS SELECT * FROM 'data/processed/medicoes.parquet'")
    con.sql("CREATE VIEW acudes AS SELECT * FROM 'data/processed/acudes.parquet'")

    conjunto = calcular_conjunto_fixo(con)
    SAIDA.write_text(json.dumps(conjunto, indent=2), encoding="utf-8")

    stats = con.sql(
        """
        SELECT
            count(*) AS total_acudes,
            (SELECT count(*) FROM acudes WHERE id IN (SELECT UNNEST($conjunto))) AS no_conjunto,
            (SELECT sum(capacidade_hm3) FROM acudes) AS capacidade_total,
            (SELECT sum(capacidade_hm3) FROM acudes WHERE id IN (SELECT UNNEST($conjunto))) AS capacidade_conjunto,
            (SELECT count(DISTINCT bacia) FROM acudes) AS bacias_total,
            (SELECT count(DISTINCT bacia) FROM acudes WHERE id IN (SELECT UNNEST($conjunto))) AS bacias_cobertas
        FROM acudes
        """,
        params={"conjunto": conjunto},
    ).fetchall()[0]
    total_acudes, no_conjunto, capacidade_total, capacidade_conjunto, bacias_total, bacias_cobertas = stats

    print(f"conjunto fixo: {no_conjunto} de {total_acudes} açudes")
    print(
        f"capacidade coberta: {capacidade_conjunto:.1f} de {capacidade_total:.1f} hm³ "
        f"({capacidade_conjunto / capacidade_total * 100:.1f}%)"
    )
    print(f"bacias cobertas: {bacias_cobertas} de {bacias_total}")
    print(f"salvo em {SAIDA}")
