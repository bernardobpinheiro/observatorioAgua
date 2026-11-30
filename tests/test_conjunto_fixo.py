import unittest

import duckdb
import pyarrow as pa

from processamento.conjunto_fixo import calcular_conjunto_fixo


def _conexao(linhas: list[dict]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    tabela = pa.Table.from_pylist(linhas)
    con.sql("CREATE TABLE medicoes AS SELECT acude_id, CAST(data AS DATE) AS data FROM tabela")
    return con


def _dias(acude_id: int, datas: list[str]) -> list[dict]:
    return [{"acude_id": acude_id, "data": d} for d in datas]


class TestCalcularConjuntoFixo(unittest.TestCase):
    def test_inclui_acude_antigo_e_completo(self):
        linhas = _dias(1, [f"2005-01-{d:02d}" for d in range(1, 11)])
        conjunto = calcular_conjunto_fixo(_conexao(linhas), ano_inicio_limite=2010, cobertura_minima=0.9)
        self.assertEqual(conjunto, [1])

    def test_exclui_acude_que_comeca_depois_do_limite(self):
        linhas = _dias(2, [f"2015-01-{d:02d}" for d in range(1, 11)])
        conjunto = calcular_conjunto_fixo(_conexao(linhas), ano_inicio_limite=2010, cobertura_minima=0.9)
        self.assertEqual(conjunto, [])

    def test_exclui_acude_antigo_mas_com_muita_lacuna(self):
        # 10 dias de intervalo (01 a 10), só 5 com dado -> 50% de cobertura
        linhas = _dias(3, ["2005-01-01", "2005-01-02", "2005-01-03", "2005-01-09", "2005-01-10"])
        conjunto = calcular_conjunto_fixo(_conexao(linhas), ano_inicio_limite=2010, cobertura_minima=0.9)
        self.assertEqual(conjunto, [])


if __name__ == "__main__":
    unittest.main()
