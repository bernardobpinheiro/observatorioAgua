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


if __name__ == "__main__":
    unittest.main()
