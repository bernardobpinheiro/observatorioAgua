"""Roda as checagens de qualidade em processamento/qualidade.py contra
data/processed/medicoes.parquet e imprime um resumo.
"""
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from processamento import qualidade  # noqa: E402

if __name__ == "__main__":
    con = duckdb.connect()
    con.sql("CREATE VIEW medicoes AS SELECT * FROM 'data/processed/medicoes.parquet'")
    con.sql("CREATE VIEW acudes AS SELECT * FROM 'data/processed/acudes.parquet'")

    achados_lacunas = qualidade.lacunas(con)
    achados_duplicados = qualidade.duplicados(con)
    achados_sequencias = qualidade.sequencias_repetidas(con, min_dias=5)
    achados_bruscas = qualidade.mudancas_bruscas(con)

    print(f"lacunas: {len(achados_lacunas)} dias faltando")
    print(f"duplicados: {len(achados_duplicados)} (deveria ser 0)")
    print(f"sequências de valor repetido (>=5 dias): {len(achados_sequencias)}")
    print(f"mudanças bruscas (limiar por faixa de capacidade): {len(achados_bruscas)}")

    if achados_lacunas:
        datas = sorted({a["data"] for a in achados_lacunas})
        acudes_afetados = sorted({a["acude_id"] for a in achados_lacunas})
        print(f"  datas com lacuna: {datas[:10]}{' ...' if len(datas) > 10 else ''}")
        print(f"  açudes afetados: {len(acudes_afetados)} de 144")
        if len(acudes_afetados) == 144:
            print("  -> todos os açudes, mesma(s) data(s): lacuna do portal inteiro, não de um açude isolado")
