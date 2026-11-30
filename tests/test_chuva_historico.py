import unittest

from coletor.chuva_historico import gerar_meses


class TestGerarMeses(unittest.TestCase):
    def test_um_ano_completo(self):
        meses = list(gerar_meses(2020, 2020, 12))
        self.assertEqual(meses[0], (2020, 1))
        self.assertEqual(meses[-1], (2020, 12))
        self.assertEqual(len(meses), 12)

    def test_varios_anos_para_mes_parcial(self):
        meses = list(gerar_meses(2020, 2022, 4))
        self.assertEqual(meses[0], (2020, 1))
        self.assertEqual(meses[-1], (2022, 4))
        # 12 (2020) + 12 (2021) + 4 (2022)
        self.assertEqual(len(meses), 28)

    def test_mesmo_ano_inicio_e_fim(self):
        self.assertEqual(list(gerar_meses(2026, 2026, 3)), [(2026, 1), (2026, 2), (2026, 3)])


if __name__ == "__main__":
    unittest.main()
