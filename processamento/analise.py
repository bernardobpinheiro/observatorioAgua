"""Fase 6: medir perda de água no período seco, classificar anos por
chuva, e uma regra simples de projeção — tudo que NÃO é "a projeção e a
avaliação do erro" (ver PLANO.md, "O que implementar pessoalmente").
"""
from datetime import date, timedelta

import duckdb

# Ceará: quadra chuvosa oficial é jan-jun; o período seco começa em
# julho. Perda do período seco = volume no fim de junho menos volume no
# fim de dezembro (ou a última leitura disponível de cada janela, pra
# tolerar lacunas — ver docs/qualidade.md).
FIM_QUADRA_CHUVOSA = (6, 30)
FIM_ANO = (12, 31)

# Limiar de classificação seco/chuvoso: ±15% de desvio na chuva anual
# em relação à normal. Não é uma convenção oficial — é um corte redondo
# que, nos dados reais (2002-2026), separa bem a seca de 2012-2017
# (desvios de -16% a -55%) dos anos claramente chuvosos (2009, 2011,
# 2020, 2022, todos >= +15%), deixando ~9 dos 25 anos como "normal".
LIMIAR_DESVIO_PERC = 15.0


def _linhas(relacao) -> list[dict]:
    return relacao.arrow().read_all().to_pylist()


def perda_periodo_seco(con: duckdb.DuckDBPyConnection, ano: int) -> list[dict]:
    """Perda de água por açude no período seco de `ano`: volume na
    última leitura até 30/06 menos volume na última leitura até 31/12
    (ou até hoje, se o ano ainda não terminou).
    """
    return _linhas(
        con.sql(
            """
            WITH chuvoso AS (
                SELECT acude_id, data, volume_hm3, volume_perc,
                       row_number() OVER (PARTITION BY acude_id ORDER BY data DESC) AS rn
                FROM medicoes WHERE data <= $data_chuvoso
            ),
            seco AS (
                SELECT acude_id, data, volume_hm3, volume_perc,
                       row_number() OVER (PARTITION BY acude_id ORDER BY data DESC) AS rn
                FROM medicoes WHERE data <= $data_seco
            )
            SELECT
                c.acude_id,
                CAST(c.data AS VARCHAR) AS data_inicio, c.volume_perc AS volume_perc_inicio,
                CAST(s.data AS VARCHAR) AS data_fim, s.volume_perc AS volume_perc_fim,
                c.volume_hm3 - s.volume_hm3 AS perda_hm3,
                c.volume_perc - s.volume_perc AS perda_pp
            FROM (SELECT * FROM chuvoso WHERE rn = 1) c
            JOIN (SELECT * FROM seco WHERE rn = 1) s ON s.acude_id = c.acude_id
            WHERE s.data > c.data
            ORDER BY c.acude_id
            """,
            params={
                "data_chuvoso": date(ano, *FIM_QUADRA_CHUVOSA),
                "data_seco": date(ano, *FIM_ANO),
            },
        )
    )


def perda_periodo_seco_por_bacia(con: duckdb.DuckDBPyConnection, ano: int) -> list[dict]:
    """Mesma perda, agregada por bacia — soma de perda_hm3 e de
    capacidade (mesma regra de agregação da Fase 5: nunca média simples
    de percentuais, sempre hm³ dividido por hm³).
    """
    return _linhas(
        con.sql(
            """
            WITH chuvoso AS (
                SELECT acude_id, data, volume_hm3,
                       row_number() OVER (PARTITION BY acude_id ORDER BY data DESC) AS rn
                FROM medicoes WHERE data <= $data_chuvoso
            ),
            seco AS (
                SELECT acude_id, data, volume_hm3,
                       row_number() OVER (PARTITION BY acude_id ORDER BY data DESC) AS rn
                FROM medicoes WHERE data <= $data_seco
            ),
            perda_por_acude AS (
                SELECT c.acude_id, c.volume_hm3 - s.volume_hm3 AS perda_hm3
                FROM (SELECT * FROM chuvoso WHERE rn = 1) c
                JOIN (SELECT * FROM seco WHERE rn = 1) s ON s.acude_id = c.acude_id
                WHERE s.data > c.data
            )
            SELECT
                a.bacia,
                count(*) AS num_acudes,
                sum(p.perda_hm3) AS perda_total_hm3,
                sum(a.capacidade_hm3) AS capacidade_total_hm3,
                sum(p.perda_hm3) / sum(a.capacidade_hm3) * 100 AS perda_pp
            FROM perda_por_acude p
            JOIN acudes a ON a.id = p.acude_id
            GROUP BY a.bacia
            ORDER BY a.bacia
            """,
            params={
                "data_chuvoso": date(ano, *FIM_QUADRA_CHUVOSA),
                "data_seco": date(ano, *FIM_ANO),
            },
        )
    )


def classificar_anos_chuva(con: duckdb.DuckDBPyConnection) -> list[dict]:
    """Classifica cada ano como 'seco', 'chuvoso' ou 'normal', a partir
    do desvio da chuva anual (soma de todas as regiões) em relação à
    normal — ver LIMIAR_DESVIO_PERC acima.
    """
    linhas = _linhas(
        con.sql(
            """
            SELECT ano, sum(chuva_mm) AS chuva_total_mm, sum(normal_mm) AS normal_total_mm,
                   (sum(chuva_mm) - sum(normal_mm)) / sum(normal_mm) * 100 AS desvio_perc
            FROM chuva_regiao GROUP BY ano ORDER BY ano
            """
        )
    )
    for linha in linhas:
        if linha["desvio_perc"] <= -LIMIAR_DESVIO_PERC:
            linha["classificacao"] = "seco"
        elif linha["desvio_perc"] >= LIMIAR_DESVIO_PERC:
            linha["classificacao"] = "chuvoso"
        else:
            linha["classificacao"] = "normal"
    return linhas


def regra_simples(serie_recente: list[tuple[str, float]]) -> float | None:
    """Regra de comparação simples (não é "a projeção"): taxa média de
    variação diária de volume_perc nos últimos pontos de
    `serie_recente` (lista de (data_iso, volume_perc), em ordem
    cronológica). Só serve pra ter uma régua — a projeção de verdade
    (ver `projecao()`) precisa superar isso ou documentar por que não.
    """
    if len(serie_recente) < 2:
        return None
    primeiro_valor = serie_recente[0][1]
    ultimo_valor = serie_recente[-1][1]
    dias = (date.fromisoformat(serie_recente[-1][0]) - date.fromisoformat(serie_recente[0][0])).days
    if dias <= 0:
        return None
    return (ultimo_valor - primeiro_valor) / dias


def dias_ate_limite(volume_perc_atual: float, taxa_diaria_pp: float, limite_perc: float = 30.0) -> float | None:
    """Quantos dias até `volume_perc_atual` atingir `limite_perc`, dada
    uma taxa de variação diária constante (pontos percentuais/dia).
    `None` quando já está abaixo do limite, ou quando a taxa não está
    levando pra lá (subindo, ou parada).
    """
    if volume_perc_atual <= limite_perc:
        return None
    if taxa_diaria_pp >= 0:
        return None
    return (volume_perc_atual - limite_perc) / -taxa_diaria_pp


JANELA_REGRESSAO_DIAS = 30


def _regressao_linear(pontos: list[tuple[float, float]]) -> tuple[float, float]:
    """Mínimos quadrados simples: devolve (intercepto, inclinação) para
    y = intercepto + inclinação * x.
    """
    n = len(pontos)
    media_x = sum(x for x, _ in pontos) / n
    media_y = sum(y for _, y in pontos) / n
    numerador = sum((x - media_x) * (y - media_y) for x, y in pontos)
    denominador = sum((x - media_x) ** 2 for x, _ in pontos)
    inclinacao = numerador / denominador if denominador else 0.0
    intercepto = media_y - inclinacao * media_x
    return intercepto, inclinacao


def projecao(
    con: duckdb.DuckDBPyConnection,
    acude_id: int,
    data_referencia: str,
    janela_dias: int = JANELA_REGRESSAO_DIAS,
    limite_perc: float = 30.0,
) -> dict:
    """Projeta dias até `limite_perc` por regressão linear (mínimos
    quadrados) sobre os últimos `janela_dias` dias até `data_referencia`
    — nunca olha depois dessa data, o que é o que torna possível testar
    isso em anos passados (backteste) sem trapacear com dado futuro.

    Padrão de 30 dias, escolhido por backteste (ver docs/projecao.md),
    não por suposição: testei de 30 a 365 dias contra 713 cruzamentos
    reais de `limite_perc`, e o erro piora de forma monótona conforme a
    janela cresce — uma janela maior (ex.: 365 dias, testado primeiro)
    mistura a quadra chuvosa com o período seco na mesma reta, diluindo
    a inclinação e subestimando a urgência da seca em andamento. 30
    dias foi a única janela testada que superou a `regra_simples()`
    (mediana de erro 13,7 dias vs. 20,0).
    """
    data_fim = date.fromisoformat(data_referencia)
    data_ini = data_fim - timedelta(days=janela_dias)

    linhas = con.sql(
        """
        SELECT CAST(data AS VARCHAR) AS data, volume_perc
        FROM medicoes
        WHERE acude_id = $id AND data BETWEEN $data_ini AND $data_fim
        ORDER BY data
        """,
        params={"id": acude_id, "data_ini": data_ini, "data_fim": data_fim},
    ).fetchall()

    if len(linhas) < 2:
        return {
            "metodo": "regressao_linear",
            "janela_dias": janela_dias,
            "num_pontos": len(linhas),
            "dias_estimados": None,
            "motivo": "dados insuficientes na janela",
        }

    primeira_data = date.fromisoformat(linhas[0][0])
    pontos = [((date.fromisoformat(d) - primeira_data).days, v) for d, v in linhas]
    intercepto, inclinacao = _regressao_linear(pontos)

    x_atual = pontos[-1][0]
    volume_perc_estimado = intercepto + inclinacao * x_atual
    dias = dias_ate_limite(volume_perc_estimado, inclinacao, limite_perc)

    return {
        "metodo": "regressao_linear",
        "janela_dias": janela_dias,
        "num_pontos": len(pontos),
        "taxa_diaria_pp": inclinacao,
        "volume_perc_estimado": volume_perc_estimado,
        "dias_estimados": dias,
    }
