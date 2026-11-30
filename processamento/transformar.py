"""Gera data/processed/*.parquet a partir de data/raw/, seguindo o esquema
em docs/esquema.md. Reconstrói tudo do zero a cada execução — nunca edita
data/raw/, que continua sendo a fonte de verdade.
"""
from pathlib import Path

import duckdb
import pyarrow as pa

from . import ler_raw as ler

RAW = Path("data/raw")
PROCESSED = Path("data/processed")


def _escrever_parquet(linhas: list[dict], caminho: Path, conversoes_data: list[str] = ()) -> int:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    if not linhas:
        raise ValueError(f"nenhuma linha para escrever em {caminho} — algo está vazio em data/raw/")
    tabela = pa.Table.from_pylist(linhas)
    con = duckdb.connect()
    colunas = ", ".join(
        f"CAST({c} AS DATE) AS {c}" if c in conversoes_data else c for c in tabela.column_names
    )
    con.sql(f"CREATE TABLE t AS SELECT {colunas} FROM tabela")
    con.sql(f"COPY t TO '{caminho}' (FORMAT PARQUET)")
    return len(linhas)


def gerar_tudo(raw: Path = RAW, processed: Path = PROCESSED) -> dict[str, int]:
    resultado = {}

    acudes = ler.ler_acudes(raw / "portal" / "snapshot" / _snapshot_mais_recente(raw))
    resultado["acudes"] = _escrever_parquet(acudes, processed / "acudes.parquet")

    capacidades = {a["id"]: a["capacidade_hm3"] for a in acudes}
    medicoes = ler.ler_medicoes(raw / "portal" / "serie", capacidades)
    resultado["medicoes"] = _escrever_parquet(
        medicoes, processed / "medicoes.parquet", conversoes_data=["data"]
    )

    chuva_regiao = ler.ler_chuva_mensal(
        raw / "funceme" / "mensal" / "regioes", "regiao_id", incluir_npostos=False
    )
    resultado["chuva_regiao"] = _escrever_parquet(chuva_regiao, processed / "chuva_regiao.parquet")

    chuva_subbacia = ler.ler_chuva_mensal(
        raw / "funceme" / "mensal" / "sub-bacias", "subbacia_id", incluir_npostos=True
    )
    resultado["chuva_subbacia"] = _escrever_parquet(
        chuva_subbacia, processed / "chuva_subbacia.parquet"
    )

    execucoes = ler.ler_execucoes(raw / "execucoes_coleta.jsonl")
    resultado["execucoes_coleta"] = _escrever_parquet(
        execucoes,
        processed / "execucoes_coleta.parquet",
        conversoes_data=["periodo_ini", "periodo_fim"],
    )

    return resultado


def _snapshot_mais_recente(raw: Path) -> str:
    pasta = raw / "portal" / "snapshot"
    arquivos = sorted(pasta.glob("*.json"))
    if not arquivos:
        raise FileNotFoundError(f"nenhum snapshot em {pasta}")
    return arquivos[-1].name
