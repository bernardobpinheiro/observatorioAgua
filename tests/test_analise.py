import unittest

import duckdb
import pyarrow as pa

from processamento import analise


def _conexao_medicoes(acudes: list[dict], medicoes: list[dict]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    tabela_acudes = pa.Table.from_pylist(acudes)
    con.sql("CREATE TABLE acudes AS SELECT * FROM tabela_acudes")
    tabela_medicoes = pa.Table.from_pylist(medicoes)
    con.sql(
        "CREATE TABLE medicoes AS SELECT acude_id, CAST(data AS DATE) AS data, "
        "volume_hm3, volume_perc FROM tabela_medicoes"
    )
    return con


ACUDE_A = {"id": 1, "nome": "A", "municipio": "M", "bacia": "Acaraú",
           "capacidade_hm3": 100.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000}
ACUDE_B = {"id": 2, "nome": "B", "municipio": "M", "bacia": "Acaraú",
           "capacidade_hm3": 50.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000}


class TestPerdaPeriodoSeco(unittest.TestCase):
    def test_calcula_perda_entre_fim_de_junho_e_fim_de_dezembro(self):
        medicoes = [
            {"acude_id": 1, "data": "2026-06-30", "volume_hm3": 80.0, "volume_perc": 80.0},
            {"acude_id": 1, "data": "2026-12-31", "volume_hm3": 50.0, "volume_perc": 50.0},
        ]
        con = _conexao_medicoes([ACUDE_A], medicoes)
        resultado = analise.perda_periodo_seco(con, 2026)
        self.assertEqual(len(resultado), 1)
        self.assertEqual(resultado[0]["perda_hm3"], 30.0)
        self.assertEqual(resultado[0]["perda_pp"], 30.0)

    def test_usa_leitura_mais_proxima_quando_data_exata_falta(self):
        # sem leitura exatamente em 30/06 nem 31/12 — usa a mais recente
        # disponível até cada uma dessas datas
        medicoes = [
            {"acude_id": 1, "data": "2026-06-25", "volume_hm3": 80.0, "volume_perc": 80.0},
            {"acude_id": 1, "data": "2026-12-20", "volume_hm3": 60.0, "volume_perc": 60.0},
        ]
        con = _conexao_medicoes([ACUDE_A], medicoes)
        resultado = analise.perda_periodo_seco(con, 2026)
        self.assertEqual(resultado[0]["data_inicio"], "2026-06-25")
        self.assertEqual(resultado[0]["data_fim"], "2026-12-20")
        self.assertEqual(resultado[0]["perda_hm3"], 20.0)


class TestPerdaPeriodoSecoPorBacia(unittest.TestCase):
    def test_soma_perda_e_capacidade_da_bacia(self):
        medicoes = [
            {"acude_id": 1, "data": "2026-06-30", "volume_hm3": 80.0, "volume_perc": 80.0},
            {"acude_id": 1, "data": "2026-12-31", "volume_hm3": 50.0, "volume_perc": 50.0},
            {"acude_id": 2, "data": "2026-06-30", "volume_hm3": 40.0, "volume_perc": 80.0},
            {"acude_id": 2, "data": "2026-12-31", "volume_hm3": 30.0, "volume_perc": 60.0},
        ]
        con = _conexao_medicoes([ACUDE_A, ACUDE_B], medicoes)
        resultado = analise.perda_periodo_seco_por_bacia(con, 2026)
        self.assertEqual(len(resultado), 1)
        bacia = resultado[0]
        self.assertEqual(bacia["num_acudes"], 2)
        self.assertEqual(bacia["perda_total_hm3"], 40.0)  # 30 + 10
        self.assertEqual(bacia["capacidade_total_hm3"], 150.0)
        self.assertAlmostEqual(bacia["perda_pp"], 40.0 / 150.0 * 100)


class TestClassificarAnosChuva(unittest.TestCase):
    def _conexao_chuva(self, linhas: list[dict]) -> duckdb.DuckDBPyConnection:
        con = duckdb.connect()
        tabela = pa.Table.from_pylist(linhas)
        con.sql("CREATE TABLE chuva_regiao AS SELECT * FROM tabela")
        return con

    def test_classifica_seco_chuvoso_e_normal(self):
        linhas = [
            {"regiao_id": 1, "ano": 2012, "mes": 1, "chuva_mm": 50.0, "normal_mm": 100.0},
            {"regiao_id": 1, "ano": 2009, "mes": 1, "chuva_mm": 150.0, "normal_mm": 100.0},
            {"regiao_id": 1, "ano": 2018, "mes": 1, "chuva_mm": 101.0, "normal_mm": 100.0},
        ]
        con = self._conexao_chuva(linhas)
        resultado = {l["ano"]: l["classificacao"] for l in analise.classificar_anos_chuva(con)}
        self.assertEqual(resultado[2012], "seco")
        self.assertEqual(resultado[2009], "chuvoso")
        self.assertEqual(resultado[2018], "normal")


class TestRegraSimples(unittest.TestCase):
    def test_calcula_taxa_media_diaria(self):
        serie = [("2026-01-01", 80.0), ("2026-01-11", 70.0)]  # -10pp em 10 dias
        self.assertAlmostEqual(analise.regra_simples(serie), -1.0)

    def test_poucos_pontos_retorna_none(self):
        self.assertIsNone(analise.regra_simples([("2026-01-01", 80.0)]))
        self.assertIsNone(analise.regra_simples([]))


class TestDiasAteLimite(unittest.TestCase):
    def test_calcula_dias_quando_declinando(self):
        self.assertAlmostEqual(analise.dias_ate_limite(50.0, -1.0, limite_perc=30.0), 20.0)

    def test_none_quando_ja_abaixo_do_limite(self):
        self.assertIsNone(analise.dias_ate_limite(20.0, -1.0, limite_perc=30.0))

    def test_none_quando_taxa_nao_e_negativa(self):
        self.assertIsNone(analise.dias_ate_limite(50.0, 0.5, limite_perc=30.0))
        self.assertIsNone(analise.dias_ate_limite(50.0, 0.0, limite_perc=30.0))


class TestRegressaoLinear(unittest.TestCase):
    def test_reta_perfeita(self):
        # y = 80 - 0.5x, sem ruído nenhum
        pontos = [(x, 80.0 - 0.5 * x) for x in range(10)]
        intercepto, inclinacao = analise._regressao_linear(pontos)
        self.assertAlmostEqual(intercepto, 80.0)
        self.assertAlmostEqual(inclinacao, -0.5)


def _serie_linear_declinio(acude_id: int, data_ini: str, dias: int, valor_ini: float, taxa: float) -> list[dict]:
    from datetime import date, timedelta

    inicio = date.fromisoformat(data_ini)
    return [
        {
            "acude_id": acude_id,
            "data": (inicio + timedelta(days=i)).isoformat(),
            "volume_hm3": 0.0,
            "volume_perc": valor_ini + taxa * i,
        }
        for i in range(dias)
    ]


class TestProjecao(unittest.TestCase):
    def test_projeta_dias_ate_limite_numa_tendencia_de_declinio(self):
        # 100 dias caindo 0.2pp/dia, de 80% (dia 0) até 2026-04-10 (dia 99, 60,2%)
        medicoes = _serie_linear_declinio(1, "2026-01-01", 100, 80.0, -0.2)
        con = _conexao_medicoes([ACUDE_A], medicoes)

        resultado = analise.projecao(con, 1, "2026-04-10", janela_dias=365)
        self.assertEqual(resultado["metodo"], "regressao_linear")
        self.assertAlmostEqual(resultado["taxa_diaria_pp"], -0.2, places=6)
        # a 0,2pp/dia, de 60,2% até 30% são 151 dias
        self.assertAlmostEqual(resultado["dias_estimados"], 151.0, places=3)

    def test_nao_usa_dado_depois_da_data_referencia(self):
        # mesma serie de declínio, mas com mais 50 dias de dado "futuro"
        # subindo rápido — se a projeção enxergar isso, o resultado muda
        medicoes = _serie_linear_declinio(1, "2026-01-01", 100, 80.0, -0.2)
        medicoes += _serie_linear_declinio(1, "2026-04-11", 50, 59.8, 1.0)
        con = _conexao_medicoes([ACUDE_A], medicoes)

        resultado = analise.projecao(con, 1, "2026-04-10", janela_dias=365)
        self.assertAlmostEqual(resultado["taxa_diaria_pp"], -0.2, places=6)

    def test_dados_insuficientes_na_janela(self):
        medicoes = _serie_linear_declinio(1, "2026-01-01", 1, 80.0, -0.2)
        con = _conexao_medicoes([ACUDE_A], medicoes)
        resultado = analise.projecao(con, 1, "2026-01-01", janela_dias=365)
        self.assertIsNone(resultado["dias_estimados"])
        self.assertIn("motivo", resultado)

    def test_janela_padrao_e_a_que_venceu_o_backteste(self):
        # 30 dias foi a única janela testada (de 30 a 365, ver
        # docs/projecao.md) que superou a regra_simples no backteste
        # contra 713 cruzamentos reais de limite_perc.
        self.assertEqual(analise.JANELA_REGRESSAO_DIAS, 30)


if __name__ == "__main__":
    unittest.main()
