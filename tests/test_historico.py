import unittest
from datetime import date

from coletor.historico import gerar_blocos


class TestGerarBlocos(unittest.TestCase):
    def test_intervalo_menor_que_um_bloco_fica_num_bloco_so(self):
        blocos = gerar_blocos("2026-10-01", "2026-11-02", dias_por_bloco=365)
        self.assertEqual(blocos, [("2026-10-01", "2026-11-02")])

    def test_quebra_dez_anos_em_blocos_de_um_ano(self):
        blocos = gerar_blocos("2016-01-01", "2026-01-01", dias_por_bloco=365)
        # cobre o intervalo inteiro, sem buracos nem sobreposição
        self.assertEqual(blocos[0][0], "2016-01-01")
        self.assertEqual(blocos[-1][1], "2026-01-01")
        for (_, fim_atual), (prox_ini, _) in zip(blocos, blocos[1:]):
            dias_entre = (date.fromisoformat(prox_ini) - date.fromisoformat(fim_atual)).days
            self.assertEqual(dias_entre, 1, "blocos devem ser consecutivos, sem buraco nem overlap")

    def test_um_unico_dia(self):
        self.assertEqual(gerar_blocos("2026-01-01", "2026-01-01"), [("2026-01-01", "2026-01-01")])

    def test_data_ini_depois_de_data_fim_e_erro(self):
        with self.assertRaises(ValueError):
            gerar_blocos("2026-02-01", "2026-01-01")


if __name__ == "__main__":
    unittest.main()
