"""Checagens de qualidade sobre a tabela medicoes (já em data/processed/),
via DuckDB. Cada função recebe uma conexão com uma view/tabela `medicoes`
já registrada, e devolve uma lista de dicts (achados), nunca levanta erro
por achar um problema — achar é o objetivo, não uma falha do código.
"""
import duckdb


def _linhas(relacao) -> list[dict]:
    return relacao.arrow().read_all().to_pylist()


def lacunas(con: duckdb.DuckDBPyConnection) -> list[dict]:
    """Dias faltando na série de cada açude, entre a primeira medição
    *daquele açude* (não antes — açude construído depois de 2002 não tem
    "lacuna" nos anos em que simplesmente não existia) e a última data
    coletada em qualquer açude.
    """
    return _linhas(
        con.sql(
            """
            WITH inicio_por_acude AS (
                SELECT acude_id, min(data) AS inicio
                FROM medicoes GROUP BY acude_id
            ),
            fim_global AS (SELECT max(data) AS fim FROM medicoes),
            dias_esperados AS (
                SELECT i.acude_id, unnest(generate_series(i.inicio, f.fim, INTERVAL 1 DAY))::DATE AS data
                FROM inicio_por_acude i CROSS JOIN fim_global f
            )
            SELECT d.acude_id, d.data
            FROM dias_esperados d
            LEFT JOIN medicoes m ON m.acude_id = d.acude_id AND m.data = d.data
            WHERE m.data IS NULL
            ORDER BY d.acude_id, d.data
            """
        )
    )


def duplicados(con: duckdb.DuckDBPyConnection) -> list[dict]:
    """Mais de uma linha para o mesmo açude+data. Rede de segurança: a
    etapa de leitura (processamento/ler_raw.py) já deveria ter impedido
    isso ao gerar o Parquet — se aparecer algo aqui, é um bug na leitura,
    não um problema dos dados originais.
    """
    return _linhas(
        con.sql(
            """
            SELECT acude_id, data, count(*) AS ocorrencias
            FROM medicoes GROUP BY acude_id, data HAVING count(*) > 1
            ORDER BY ocorrencias DESC
            """
        )
    )


def sequencias_repetidas(con: duckdb.DuckDBPyConnection, min_dias: int = 5) -> list[dict]:
    """Sequências de `min_dias` dias consecutivos ou mais com o mesmo
    volume_hm3 exato, por açude.

    min_dias=5 é um limiar inicial, não uma regra validada: a motivação
    é o achado da Fase 1 de que açudes pequenos (capacidade < 1 hm³) têm
    baixa resolução no campo volume e ficam "parados" por várias casas
    decimais iguais sem o sensor estar realmente travado (ver
    docs/fontes.md, caso Tijuquinha). Ajuste se o relatório vier com
    muito ruído de açudes pequenos ou pouco sensível nos grandes.
    """
    return _linhas(
        con.sql(
            f"""
            WITH enumerado AS (
                SELECT acude_id, data, volume_hm3,
                       data - CAST(
                           row_number() OVER (PARTITION BY acude_id, volume_hm3 ORDER BY data) AS INTEGER
                       ) AS grupo
                FROM medicoes
            )
            SELECT acude_id, volume_hm3, min(data) AS inicio, max(data) AS fim, count(*) AS dias
            FROM enumerado
            GROUP BY acude_id, volume_hm3, grupo
            HAVING count(*) >= {min_dias}
            ORDER BY dias DESC
            """
        )
    )


def mudancas_bruscas(
    con: duckdb.DuckDBPyConnection,
    limite_pequeno_pp: float = 20.0,
    limite_medio_pp: float = 10.0,
    limite_grande_pp: float = 3.0,
    corte_pequeno_hm3: float = 1.0,
    corte_medio_hm3: float = 50.0,
) -> list[dict]:
    """Dias em que volume_perc mudou mais que o limite em relação ao dia
    anterior do mesmo açude (o primeiro dia de cada açude não conta —
    não existe "dia anterior" pra ele).

    Limiar por faixa de capacidade, não um valor único: açudes pequenos
    (capacidade < `corte_pequeno_hm3`) naturalmente variam mais rápido em
    % (ver docs/fontes.md, caso Tijuquinha) e teriam falso alarme num
    limiar pensado pra um açude grande como o Castanhão. Os valores
    (20 / 10 / 3 pp, cortes em 1 e 50 hm³) são um ponto de partida —
    ajuste quando o relatório contra dado real mostrar muito ruído ou
    pouca sensibilidade numa faixa.
    """
    return _linhas(
        con.sql(
            f"""
            WITH com_dia_anterior AS (
                SELECT
                    m.acude_id, m.data, m.volume_perc,
                    lag(m.volume_perc) OVER (PARTITION BY m.acude_id ORDER BY m.data) AS volume_perc_anterior,
                    a.capacidade_hm3
                FROM medicoes m JOIN acudes a ON a.id = m.acude_id
            ),
            com_limite AS (
                SELECT *,
                    abs(volume_perc - volume_perc_anterior) AS variacao_pp,
                    CASE
                        WHEN capacidade_hm3 < {corte_pequeno_hm3} THEN {limite_pequeno_pp}
                        WHEN capacidade_hm3 < {corte_medio_hm3} THEN {limite_medio_pp}
                        ELSE {limite_grande_pp}
                    END AS limite_pp
                FROM com_dia_anterior
                WHERE volume_perc_anterior IS NOT NULL
            )
            SELECT acude_id, data, volume_perc_anterior, volume_perc, variacao_pp, limite_pp
            FROM com_limite
            WHERE variacao_pp > limite_pp
            ORDER BY variacao_pp DESC
            """
        )
    )
