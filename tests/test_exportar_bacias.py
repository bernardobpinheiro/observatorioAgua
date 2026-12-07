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


class TestGerarBacias(unittest.TestCase):
    def test_soma_capacidade_e_usa_o_volume_mais_recente_de_cada_acude_na_bacia(self):
        acudes = [
            {"id": 1, "nome": "A", "municipio": "M", "bacia": "Alto Jaguaribe",
             "capacidade_hm3": 100.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000},
            {"id": 2, "nome": "B", "municipio": "M", "bacia": "Alto Jaguaribe",
             "capacidade_hm3": 50.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000},
        ]
        medicoes = [
            {"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 40.0,
             "volume_perc": 40.0, "acima_capacidade": False},
            {"acude_id": 1, "data": "2026-01-02", "nivel_m": 1.0, "volume_hm3": 50.0,
             "volume_perc": 50.0, "acima_capacidade": False},  # mais recente do açude 1
            {"acude_id": 2, "data": "2026-01-02", "nivel_m": 1.0, "volume_hm3": 25.0,
             "volume_perc": 50.0, "acima_capacidade": False},
        ]
        con = _conexao(acudes, medicoes)
        resultado = exportar.gerar_bacias(con)

        self.assertEqual(len(resultado["bacias"]), 1)
        bacia = resultado["bacias"][0]
        self.assertEqual(bacia["bacia"], "Alto Jaguaribe")
        self.assertEqual(bacia["num_acudes"], 2)
        self.assertEqual(bacia["capacidade_total_hm3"], 150.0)
        self.assertEqual(bacia["volume_total_hm3"], 75.0)  # 50 (mais recente) + 25, não 40 + 25
        self.assertAlmostEqual(bacia["volume_perc"], 50.0)

    def test_bacias_diferentes_ficam_em_entradas_separadas(self):
        acudes = [
            {"id": 1, "nome": "A", "municipio": "M", "bacia": "Alto Jaguaribe",
             "capacidade_hm3": 100.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000},
            {"id": 2, "nome": "B", "municipio": "M", "bacia": "Acaraú",
             "capacidade_hm3": 50.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000},
        ]
        medicoes = [
            {"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 50.0,
             "volume_perc": 50.0, "acima_capacidade": False},
            {"acude_id": 2, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 25.0,
             "volume_perc": 50.0, "acima_capacidade": False},
        ]
        con = _conexao(acudes, medicoes)
        resultado = exportar.gerar_bacias(con)
        nomes = {b["bacia"] for b in resultado["bacias"]}
        self.assertEqual(nomes, {"Alto Jaguaribe", "Acaraú"})

    def test_inclui_fonte_e_gerado_em(self):
        acudes = [{"id": 1, "nome": "A", "municipio": "M", "bacia": "Acaraú",
                   "capacidade_hm3": 10.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000}]
        medicoes = [{"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 5.0,
                     "volume_perc": 50.0, "acima_capacidade": False}]
        con = _conexao(acudes, medicoes)
        resultado = exportar.gerar_bacias(con)
        self.assertIn("fonte", resultado)
        self.assertIn("gerado_em", resultado)


if __name__ == "__main__":
    unittest.main()
