"""Decide se o resultado de uma coleta pode ser commitado. Usado pela
coleta diária (scripts/validar_coleta.py, rodado pelo GitHub Actions).
"""
from datetime import date, timedelta

import duckdb


def validar(
    con: duckdb.DuckDBPyConnection, contagem_anterior: int, dias_para_atraso: int = 2
) -> dict:
    """`contagem_anterior` é o nº de linhas de medicoes na última versão
    commitada — a coleta nunca deve *diminuir* os dados; se diminuiu,
    algo quebrou na leitura ou na transformação, e é mais seguro não
    sobrescrever o que já estava bom (ver PLANO.md: "manter a última
    versão válida quando houver falha").

    `dias_para_atraso`: quantos dias sem nenhuma medição nova contam
    como "dados atrasados". Isso não bloqueia o commit — a fonte pode
    estar simplesmente atrasada em publicar, não é um bug nosso — só
    sinaliza pra abrir um alerta separado.
    """
    contagem_atual = con.sql("SELECT count(*) FROM medicoes").fetchall()[0][0]
    ultima_data = con.sql("SELECT max(data) FROM medicoes").fetchall()[0][0]

    if contagem_atual < contagem_anterior:
        return {
            "ok": False,
            "atrasado": False,
            "motivo": f"medicoes encolheu: {contagem_anterior} -> {contagem_atual}",
        }

    atrasado = (date.today() - ultima_data) > timedelta(days=dias_para_atraso)
    return {"ok": True, "atrasado": atrasado, "motivo": None}
