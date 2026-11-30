"""Roda processamento/validar.py contra o Parquet recém-gerado e decide
se o resultado pode ser commitado. Usado pelo GitHub Actions
(.github/workflows/coleta-diaria.yml): recebe a contagem anterior de
medições como argumento (de scripts/contar_medicoes.py, rodado antes da
coleta) e escreve o resultado em $GITHUB_OUTPUT.

Saída: `ok` (pode commitar) e `atrasado` (dados sem atualização recente
— alerta separado, não bloqueia o commit). Sai com código 1 se `ok` for
falso, pra marcar o step como falho no workflow.
"""
import os
import sys
from pathlib import Path

import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from processamento.validar import validar  # noqa: E402

if __name__ == "__main__":
    contagem_anterior = int(sys.argv[1]) if len(sys.argv) > 1 else 0

    con = duckdb.connect()
    con.sql("CREATE VIEW medicoes AS SELECT * FROM 'data/processed/medicoes.parquet'")
    resultado = validar(con, contagem_anterior)
    print(resultado)

    caminho_saida = os.environ.get("GITHUB_OUTPUT")
    if caminho_saida:
        with open(caminho_saida, "a", encoding="utf-8") as f:
            f.write(f"ok={'true' if resultado['ok'] else 'false'}\n")
            f.write(f"atrasado={'true' if resultado['atrasado'] else 'false'}\n")

    if not resultado["ok"]:
        print(f"VALIDAÇÃO FALHOU: {resultado['motivo']}", file=sys.stderr)
        sys.exit(1)
