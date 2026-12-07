import unittest

import duckdb
import pyarrow as pa

from processamento import exportar


def _conexao(acudes: list[dict], medicoes: list[dict]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    tabela_acudes = pa.Table.from_pylist(acudes)
    con.sql("CREATE TABLE acudes AS SELECT * FROM tabela_acudes")
    tabela_medicoes = pa.Table.from_pylist(medicoes)
    con.sql(
        "CREATE TABLE medicoes AS SELECT acude_id, CAST(data AS DATE) AS data, "
        "nivel_m, volume_hm3, volume_perc, acima_capacidade FROM tabela_medicoes"
    )
    return con


ACUDE_EXEMPLO = {
    "id": 194, "nome": "Castanhão", "municipio": "Alto Santo", "bacia": "Médio Jaguaribe",
    "capacidade_hm3": 6700.0, "latitude": -5.48, "longitude": -38.45, "ano_construcao": 2004,
}


class TestGerarSituacaoAtual(unittest.TestCase):
    def test_usa_a_medicao_mais_recente_de_cada_acude(self):
        medicoes = [
            {"acude_id": 194, "data": "2026-01-01", "nivel_m": 89.0, "volume_hm3": 1800.0,
             "volume_perc": 26.0, "acima_capacidade": False},
            {"acude_id": 194, "data": "2026-01-02", "nivel_m": 89.5, "volume_hm3": 1820.0,
             "volume_perc": 27.0, "acima_capacidade": False},
        ]
        con = _conexao([ACUDE_EXEMPLO], medicoes)
        resultado = exportar.gerar_situacao_atual(con)

        self.assertEqual(len(resultado["acudes"]), 1)
        self.assertEqual(resultado["acudes"][0]["data"], "2026-01-02")
        self.assertEqual(resultado["acudes"][0]["volume_hm3"], 1820.0)

    def test_inclui_fonte_e_data_de_geracao(self):
        con = _conexao(
            [ACUDE_EXEMPLO],
            [{"acude_id": 194, "data": "2026-01-01", "nivel_m": 89.0, "volume_hm3": 1800.0,
              "volume_perc": 26.0, "acima_capacidade": False}],
        )
        resultado = exportar.gerar_situacao_atual(con)
        self.assertIn("fonte", resultado)
        self.assertIn("gerado_em", resultado)


class TestGerarAcude(unittest.TestCase):
    def test_inclui_metadados_e_serie_completa_em_ordem(self):
        medicoes = [
            {"acude_id": 194, "data": "2026-01-02", "nivel_m": 89.5, "volume_hm3": 1820.0,
             "volume_perc": 27.0, "acima_capacidade": False},
            {"acude_id": 194, "data": "2026-01-01", "nivel_m": 89.0, "volume_hm3": 1800.0,
             "volume_perc": 26.0, "acima_capacidade": False},
        ]
        con = _conexao([ACUDE_EXEMPLO], medicoes)
        resultado = exportar.gerar_acude(con, 194)

        self.assertEqual(resultado["acude"]["nome"], "Castanhão")
        self.assertEqual(len(resultado["serie"]), 2)
        self.assertEqual(resultado["serie"][0]["data"], "2026-01-01")
        self.assertEqual(resultado["serie"][1]["data"], "2026-01-02")

    def test_acude_inexistente_levanta_erro(self):
        medicoes = [{"acude_id": 194, "data": "2026-01-01", "nivel_m": 89.0, "volume_hm3": 1800.0,
                     "volume_perc": 26.0, "acima_capacidade": False}]
        con = _conexao([ACUDE_EXEMPLO], medicoes)
        with self.assertRaises(ValueError):
            exportar.gerar_acude(con, 999)


if __name__ == "__main__":
    unittest.main()
