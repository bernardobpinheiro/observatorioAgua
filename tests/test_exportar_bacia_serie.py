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


ACUDE_A = {"id": 1, "nome": "A", "municipio": "M", "bacia": "Acaraú",
           "capacidade_hm3": 100.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000}
ACUDE_B = {"id": 2, "nome": "B", "municipio": "M", "bacia": "Acaraú",
           "capacidade_hm3": 50.0, "latitude": 0.0, "longitude": 0.0, "ano_construcao": 2000}


class TestGerarBaciaSerie(unittest.TestCase):
    def test_soma_so_quem_tem_medicao_naquele_dia(self):
        medicoes = [
            # dia 1: só o açude A tem dado
            {"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 40.0,
             "volume_perc": 40.0, "acima_capacidade": False},
            # dia 2: os dois tem dado
            {"acude_id": 1, "data": "2026-01-02", "nivel_m": 1.0, "volume_hm3": 50.0,
             "volume_perc": 50.0, "acima_capacidade": False},
            {"acude_id": 2, "data": "2026-01-02", "nivel_m": 1.0, "volume_hm3": 25.0,
             "volume_perc": 50.0, "acima_capacidade": False},
        ]
        con = _conexao([ACUDE_A, ACUDE_B], medicoes)
        resultado = exportar.gerar_bacia_serie(con, "Acaraú")
        serie = resultado["serie"]

        self.assertEqual(len(serie), 2)
        dia1, dia2 = serie[0], serie[1]

        # dia 1: só o açude A conta — capacidade 100, não 150
        self.assertEqual(dia1["num_acudes"], 1)
        self.assertEqual(dia1["capacidade_total_hm3"], 100.0)
        self.assertEqual(dia1["volume_total_hm3"], 40.0)
        self.assertAlmostEqual(dia1["volume_perc"], 40.0)

        # dia 2: os dois contam
        self.assertEqual(dia2["num_acudes"], 2)
        self.assertEqual(dia2["capacidade_total_hm3"], 150.0)
        self.assertEqual(dia2["volume_total_hm3"], 75.0)
        self.assertAlmostEqual(dia2["volume_perc"], 50.0)

    def test_serie_em_ordem_cronologica(self):
        medicoes = [
            {"acude_id": 1, "data": "2026-01-03", "nivel_m": 1.0, "volume_hm3": 10.0,
             "volume_perc": 10.0, "acima_capacidade": False},
            {"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 30.0,
             "volume_perc": 30.0, "acima_capacidade": False},
        ]
        con = _conexao([ACUDE_A], medicoes)
        serie = exportar.gerar_bacia_serie(con, "Acaraú")["serie"]
        self.assertEqual([linha["data"] for linha in serie], ["2026-01-01", "2026-01-03"])

    def test_bacia_inexistente_levanta_erro(self):
        con = _conexao(
            [ACUDE_A],
            [{"acude_id": 1, "data": "2026-01-01", "nivel_m": 1.0, "volume_hm3": 10.0,
              "volume_perc": 10.0, "acima_capacidade": False}],
        )
        with self.assertRaises(ValueError):
            exportar.gerar_bacia_serie(con, "Bacia Que Não Existe")


if __name__ == "__main__":
    unittest.main()
