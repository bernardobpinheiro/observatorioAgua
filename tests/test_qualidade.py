import unittest
from datetime import date

import duckdb
import pyarrow as pa

from processamento import qualidade


def _conexao_com_medicoes(linhas: list[dict]) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    tabela = pa.Table.from_pylist(linhas)
    con.sql(
        "CREATE TABLE medicoes AS SELECT acude_id, CAST(data AS DATE) AS data, "
        "volume_hm3, volume_perc FROM tabela"
    )
    return con


def _conexao_com_medicoes_e_acudes(
    linhas_medicoes: list[dict], capacidades: dict[int, float]
) -> duckdb.DuckDBPyConnection:
    con = _conexao_com_medicoes(linhas_medicoes)
    tabela_acudes = pa.Table.from_pylist(
        [{"id": acude_id, "capacidade_hm3": cap} for acude_id, cap in capacidades.items()]
    )
    con.sql("CREATE TABLE acudes AS SELECT * FROM tabela_acudes")
    return con


class TestLacunas(unittest.TestCase):
    def test_detecta_dia_faltando_no_meio_da_serie(self):
        linhas = [
            {"acude_id": 1, "data": "2026-01-01", "volume_hm3": 10.0, "volume_perc": 50.0},
            # falta 2026-01-02
            {"acude_id": 1, "data": "2026-01-03", "volume_hm3": 10.0, "volume_perc": 50.0},
        ]
        achados = qualidade.lacunas(_conexao_com_medicoes(linhas))
        self.assertEqual(achados, [{"acude_id": 1, "data": date(2026, 1, 2)}])

    def test_nao_aponta_lacuna_antes_da_primeira_medicao_do_acude(self):
        linhas = [
            {"acude_id": 1, "data": "2002-01-01", "volume_hm3": 10.0, "volume_perc": 50.0},
            {"acude_id": 2, "data": "2020-06-01", "volume_hm3": 5.0, "volume_perc": 40.0},
            {"acude_id": 2, "data": "2020-06-02", "volume_hm3": 5.0, "volume_perc": 40.0},
        ]
        achados = qualidade.lacunas(_conexao_com_medicoes(linhas))
        # açude 2 não existe antes de 2020-06-01 — os anos de 2002 a 2020
        # não devem aparecer como lacuna dele.
        self.assertEqual([a for a in achados if a["acude_id"] == 2], [])


class TestDuplicados(unittest.TestCase):
    def test_sem_duplicatas_retorna_vazio(self):
        linhas = [{"acude_id": 1, "data": "2026-01-01", "volume_hm3": 10.0, "volume_perc": 50.0}]
        self.assertEqual(qualidade.duplicados(_conexao_com_medicoes(linhas)), [])

    def test_detecta_duplicata(self):
        linhas = [
            {"acude_id": 1, "data": "2026-01-01", "volume_hm3": 10.0, "volume_perc": 50.0},
            {"acude_id": 1, "data": "2026-01-01", "volume_hm3": 11.0, "volume_perc": 51.0},
        ]
        achados = qualidade.duplicados(_conexao_com_medicoes(linhas))
        self.assertEqual(len(achados), 1)
        self.assertEqual(achados[0]["ocorrencias"], 2)


class TestSequenciasRepetidas(unittest.TestCase):
    def test_detecta_sequencia_de_valor_igual(self):
        linhas = [
            {"acude_id": 1, "data": f"2026-01-{d:02d}", "volume_hm3": 0.41, "volume_perc": 82.0}
            for d in range(1, 7)
        ]
        achados = qualidade.sequencias_repetidas(_conexao_com_medicoes(linhas), min_dias=5)
        self.assertEqual(len(achados), 1)
        self.assertEqual(achados[0]["dias"], 6)

    def test_nao_detecta_sequencia_curta(self):
        linhas = [
            {"acude_id": 1, "data": f"2026-01-{d:02d}", "volume_hm3": 0.41, "volume_perc": 82.0}
            for d in range(1, 4)
        ]
        self.assertEqual(qualidade.sequencias_repetidas(_conexao_com_medicoes(linhas), min_dias=5), [])

    def test_valor_igual_mas_dias_nao_consecutivos_nao_conta_como_uma_sequencia_so(self):
        linhas = [
            {"acude_id": 1, "data": "2026-01-01", "volume_hm3": 0.41, "volume_perc": 82.0},
            {"acude_id": 1, "data": "2026-01-02", "volume_hm3": 0.50, "volume_perc": 90.0},
            {"acude_id": 1, "data": "2026-06-01", "volume_hm3": 0.41, "volume_perc": 82.0},
        ]
        achados = qualidade.sequencias_repetidas(_conexao_com_medicoes(linhas), min_dias=2)
        self.assertEqual(achados, [])


class TestMudancasBruscas(unittest.TestCase):
    def test_primeiro_dia_do_acude_nunca_e_mudanca_brusca(self):
        linhas = [{"acude_id": 1, "data": "2026-01-01", "volume_hm3": 100.0, "volume_perc": 50.0}]
        con = _conexao_com_medicoes_e_acudes(linhas, {1: 200.0})
        self.assertEqual(qualidade.mudancas_bruscas(con), [])

    def test_acude_grande_com_variacao_pequena_nao_e_flagrada(self):
        linhas = [
            {"acude_id": 194, "data": "2026-01-01", "volume_hm3": 1800.0, "volume_perc": 26.0},
            {"acude_id": 194, "data": "2026-01-02", "volume_hm3": 1820.0, "volume_perc": 27.0},  # +1pp
        ]
        con = _conexao_com_medicoes_e_acudes(linhas, {194: 6700.0})
        self.assertEqual(qualidade.mudancas_bruscas(con), [])

    def test_acude_grande_com_variacao_grande_e_flagrada(self):
        linhas = [
            {"acude_id": 194, "data": "2026-01-01", "volume_hm3": 1800.0, "volume_perc": 26.0},
            {"acude_id": 194, "data": "2026-01-02", "volume_hm3": 2100.0, "volume_perc": 31.0},  # +5pp
        ]
        con = _conexao_com_medicoes_e_acudes(linhas, {194: 6700.0})
        achados = qualidade.mudancas_bruscas(con)
        self.assertEqual(len(achados), 1)
        self.assertAlmostEqual(achados[0]["variacao_pp"], 5.0)

    def test_acude_pequeno_com_a_mesma_variacao_nao_e_flagrada(self):
        # mesma variação de 5pp que foi flagrada no açude grande, mas o
        # limiar pro açude pequeno (capacidade < 1 hm³) é mais tolerante
        linhas = [
            {"acude_id": 132, "data": "2026-01-01", "volume_hm3": 0.40, "volume_perc": 80.0},
            {"acude_id": 132, "data": "2026-01-02", "volume_hm3": 0.425, "volume_perc": 85.0},  # +5pp
        ]
        con = _conexao_com_medicoes_e_acudes(linhas, {132: 0.5})
        self.assertEqual(qualidade.mudancas_bruscas(con), [])


if __name__ == "__main__":
    unittest.main()
