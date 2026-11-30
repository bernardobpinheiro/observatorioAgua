"""Define o conjunto fixo de açudes usado em comparações entre anos
(Fase 6): só entram açudes com histórico longo e razoavelmente completo,
pra não comparar "ano seco vs ano chuvoso" usando um açude que só tem
3 anos de dado ou que tem buracos grandes na série.
"""
import duckdb


def calcular_conjunto_fixo(
    con: duckdb.DuckDBPyConnection,
    ano_inicio_limite: int = 2010,
    cobertura_minima: float = 0.90,
) -> list[int]:
    """IDs dos açudes que: (1) têm a primeira medição em `ano_inicio_limite`
    ou antes, e (2) cobrem pelo menos `cobertura_minima` dos dias entre a
    primeira e a última medição (dias com dado / dias no intervalo).

    Os valores padrão (2010, 90%) foram escolhidos olhando a distribuição
    real: resultam em 97 dos 144 açudes, cobrindo ~90% da capacidade total
    e pelo menos um açude em cada uma das 12 bacias — ver o relatório em
    docs/qualidade.md.
    """
    linhas = con.sql(
        """
        WITH por_acude AS (
            SELECT acude_id, min(data) AS inicio, max(data) AS fim, count(*) AS dias_com_dado
            FROM medicoes GROUP BY acude_id
        )
        SELECT acude_id
        FROM por_acude
        WHERE inicio <= make_date($ano_inicio_limite, 1, 1)
        AND dias_com_dado::DOUBLE / (fim - inicio + 1) >= $cobertura_minima
        ORDER BY acude_id
        """,
        params={"ano_inicio_limite": ano_inicio_limite, "cobertura_minima": cobertura_minima},
    ).arrow().read_all().to_pylist()
    return [linha["acude_id"] for linha in linhas]
