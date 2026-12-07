"""Gera os JSONs estáticos que o site (Fase 5) consome, a partir das
tabelas em data/processed/ (ver docs/esquema.md). Esta é só a forma de
saída — a leitura/transformação dos dados brutos já está pronta.
"""
from datetime import date, datetime, timedelta, timezone

import duckdb

FONTE = "Portal Hidrológico (Cogerh/Funceme)"

# Histórico distante não precisa de resolução diária pra mostrar
# tendência (ritmo de perda, comparação entre anos) — reduz bastante o
# tamanho dos JSONs do site sem perder o que os gráficos realmente
# usam. 4 anos cobre o que a comparação entre anos do açude mostra
# (até 4 anos mais recentes, ver site/src/paginas/PaginaAcude.tsx).
DIAS_RESOLUCAO_DIARIA = 365 * 4
INTERVALO_HISTORICO_ANTIGO_DIAS = 7


def _agora_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _desbastar_historico_antigo(serie: list[dict]) -> list[dict]:
    """Mantém resolução diária nos últimos `DIAS_RESOLUCAO_DIARIA` dias;
    antes disso, mantém 1 a cada `INTERVALO_HISTORICO_ANTIGO_DIAS` dias.
    """
    if not serie:
        return serie
    data_corte = date.fromisoformat(serie[-1]["data"]) - timedelta(days=DIAS_RESOLUCAO_DIARIA)

    resultado = []
    proxima_permitida = None
    for linha in serie:
        data_linha = date.fromisoformat(linha["data"])
        if data_linha >= data_corte:
            resultado.append(linha)
        elif proxima_permitida is None or data_linha >= proxima_permitida:
            resultado.append(linha)
            proxima_permitida = data_linha + timedelta(days=INTERVALO_HISTORICO_ANTIGO_DIAS)
    return resultado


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
    return {
        "fonte": FONTE,
        "gerado_em": _agora_iso(),
        "acude": meta[0],
        "serie": _desbastar_historico_antigo(serie),
    }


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


def gerar_bacia_serie(con: duckdb.DuckDBPyConnection, bacia: str) -> dict:
    """Série histórica agregada de uma bacia — usado no ritmo de perda
    de água na página da bacia (Fase 5).

    Mesma regra de `gerar_bacias`, estendida pra todas as datas: em cada
    dia, soma volume e capacidade só dos açudes que **têm medição
    naquele dia** (não todos os açudes da bacia) — senão um dia em que
    metade dos açudes está em lacuna (ver `docs/qualidade.md`) entraria
    com a capacidade inteira no denominador e um volume incompleto no
    numerador, subestimando o percentual artificialmente. `num_acudes`
    por linha deixa isso auditável: um dia com poucos açudes reportando
    é um sinal de que aquele ponto é menos confiável, não um erro.
    """
    if not con.sql("SELECT 1 FROM acudes WHERE bacia = $b LIMIT 1", params={"b": bacia}).fetchall():
        raise ValueError(f"bacia '{bacia}' não encontrada em acudes")

    serie = (
        con.sql(
            """
            SELECT
                CAST(m.data AS VARCHAR) AS data,
                count(*) AS num_acudes,
                sum(a.capacidade_hm3) AS capacidade_total_hm3,
                sum(m.volume_hm3) AS volume_total_hm3,
                sum(m.volume_hm3) / sum(a.capacidade_hm3) * 100 AS volume_perc
            FROM medicoes m JOIN acudes a ON a.id = m.acude_id
            WHERE a.bacia = $bacia
            GROUP BY m.data
            ORDER BY m.data
            """,
            params={"bacia": bacia},
        )
        .arrow()
        .read_all()
        .to_pylist()
    )
    return {
        "fonte": FONTE,
        "gerado_em": _agora_iso(),
        "bacia": bacia,
        "serie": _desbastar_historico_antigo(serie),
    }
