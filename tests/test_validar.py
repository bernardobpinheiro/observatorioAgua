import unittest
from datetime import date, timedelta

import duckdb
import pyarrow as pa

from processamento.validar import validar


def _conexao(ultima_data: str, contagem: int = 10) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    linhas = [
        {"acude_id": 1, "data": f"2026-01-{d:02d}"} for d in range(1, contagem)
    ] + [{"acude_id": 1, "data": ultima_data}]
    tabela = pa.Table.from_pylist(linhas)
    con.sql("CREATE TABLE medicoes AS SELECT acude_id, CAST(data AS DATE) AS data FROM tabela")
    return con


class TestValidar(unittest.TestCase):
    def test_bloqueia_se_contagem_diminuiu(self):
        hoje = date.today().isoformat()
        con = _conexao(hoje, contagem=5)
        resultado = validar(con, contagem_anterior=1000)
        self.assertFalse(resultado["ok"])
        self.assertIn("encolheu", resultado["motivo"])

    def test_permite_se_contagem_igual_ou_maior(self):
        hoje = date.today().isoformat()
        con = _conexao(hoje, contagem=5)
        resultado = validar(con, contagem_anterior=5)
        self.assertTrue(resultado["ok"])

    def test_marca_atrasado_quando_ultima_data_muito_antiga(self):
        antiga = (date.today() - timedelta(days=10)).isoformat()
        con = _conexao(antiga, contagem=5)
        resultado = validar(con, contagem_anterior=1, dias_para_atraso=2)
        self.assertTrue(resultado["ok"])
        self.assertTrue(resultado["atrasado"])

    def test_nao_marca_atrasado_quando_recente(self):
        hoje = date.today().isoformat()
        con = _conexao(hoje, contagem=5)
        resultado = validar(con, contagem_anterior=1, dias_para_atraso=2)
        self.assertFalse(resultado["atrasado"])


if __name__ == "__main__":
    unittest.main()
