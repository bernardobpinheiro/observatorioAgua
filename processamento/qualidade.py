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


def mudancas_bruscas(con: duckdb.DuckDBPyConnection, limite_pp: float) -> list[dict]:
    """Dias em que volume_perc mudou mais que `limite_pp` pontos
    percentuais em relação ao dia anterior do mesmo açude (o primeiro
    dia de cada açude não conta — não existe "dia anterior" pra ele).

    Decisões que ficam para você (há mais de uma abordagem válida):
    - Que valor de `limite_pp` faz sentido? Um valor fixo tende a gerar
      falso alarme em açudes pequenos (que naturalmente variam mais
      rápido em %, ver docs/fontes.md) e não pegar nada em açudes
      grandes como o Castanhão.
    - Vale a pena um limiar diferente por faixa de capacidade, em vez de
      um único valor fixo para os 144 açudes?
    """
    # TODO(human): implemente a comparação com o dia anterior por açude
    # (LAG() OVER (PARTITION BY acude_id ORDER BY data) é o caminho natural
    # em SQL) e o filtro pelo limite.
    raise NotImplementedError
