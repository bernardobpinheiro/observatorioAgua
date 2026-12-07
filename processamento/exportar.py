"""Gera os JSONs estáticos que o site (Fase 5) consome, a partir das
tabelas em data/processed/ (ver docs/esquema.md). Esta é só a forma de
saída — a leitura/transformação dos dados brutos já está pronta.
"""
from datetime import datetime, timezone

import duckdb

FONTE = "Portal Hidrológico (Cogerh/Funceme)"


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def gerar_situacao_atual(con: duckdb.DuckDBPyConnection) -> dict:
    """Situação mais recente de cada açude — usado no mapa e na página
    inicial do site. Uma linha por açude, não uma série.
    """
    acudes = (
        con.sql(
            """
            WITH ultima AS (
                SELECT acude_id, max(data) AS data FROM medicoes GROUP BY acude_id
            )
            SELECT
                a.id, a.nome, a.municipio, a.bacia, a.capacidade_hm3,
                a.latitude, a.longitude,
                CAST(m.data AS VARCHAR) AS data,
                m.nivel_m, m.volume_hm3, m.volume_perc, m.acima_capacidade
            FROM acudes a
            JOIN ultima u ON u.acude_id = a.id
            JOIN medicoes m ON m.acude_id = a.id AND m.data = u.data
            ORDER BY a.id
            """
        )
        .arrow()
        .read_all()
        .to_pylist()
    )
    return {"fonte": FONTE, "gerado_em": _agora_iso(), "acudes": acudes}


def gerar_acude(con: duckdb.DuckDBPyConnection, acude_id: int) -> dict:
    """Metadados + série histórica completa de um açude — usado na
    página do açude (histórico e comparação entre anos).
    """
    meta = (
        con.sql(
            """
            SELECT id, nome, municipio, bacia, capacidade_hm3, latitude, longitude,
                   ano_construcao
            FROM acudes WHERE id = $id
            """,
            params={"id": acude_id},
        )
        .arrow()
        .read_all()
        .to_pylist()
    )
    if not meta:
        raise ValueError(f"açude {acude_id} não encontrado em acudes")

    serie = (
        con.sql(
            """
            SELECT CAST(data AS VARCHAR) AS data, nivel_m, volume_hm3, volume_perc,
                   acima_capacidade
            FROM medicoes WHERE acude_id = $id ORDER BY data
            """,
            params={"id": acude_id},
        )
        .arrow()
        .read_all()
        .to_pylist()
    )
    return {"fonte": FONTE, "gerado_em": _agora_iso(), "acude": meta[0], "serie": serie}


def gerar_bacias(con: duckdb.DuckDBPyConnection) -> dict:
    """Situação agregada por bacia hidrográfica — usado na página da
    bacia. Soma volume e capacidade dos açudes da bacia na data mais
    recente de cada um, e calcula o percentual agregado.

    Deixado para implementação pessoal — ver PLANO.md, "O que
    implementar pessoalmente": "O cálculo por bacia".
    """
    bacias = (
        con.sql(
            """
            WITH ultima AS (
                SELECT acude_id, max(data) AS data FROM medicoes GROUP BY acude_id
            ),
            situacao AS (
                SELECT a.bacia, a.capacidade_hm3, m.volume_hm3
                FROM acudes a
                JOIN ultima u ON u.acude_id = a.id
                JOIN medicoes m ON m.acude_id = a.id AND m.data = u.data
            )
            SELECT
                bacia,
                count(*) AS num_acudes,
                sum(capacidade_hm3) AS capacidade_total_hm3,
                sum(volume_hm3) AS volume_total_hm3,
                sum(volume_hm3) / sum(capacidade_hm3) * 100 AS volume_perc
            FROM situacao
            GROUP BY bacia
            ORDER BY bacia
            """
        )
        .arrow()
        .read_all()
        .to_pylist()
    )
    return {"fonte": FONTE, "gerado_em": _agora_iso(), "bacias": bacias}
