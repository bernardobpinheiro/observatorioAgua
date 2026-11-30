import json
import unittest
from pathlib import Path

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


class TestAmostrasChuva(unittest.TestCase):
    """Fixa, como teste de regressão, os formatos já validados na Fase 1
    (ver docs/fontes.md) — se a Funceme mudar o formato, isso quebra aqui
    antes de quebrar o coletor em produção.
    """

    def test_regioes_tem_12_itens(self):
        d = json.loads((SAMPLES / "funceme-chuva-regioes-dia-2026-04-15.json").read_text())
        self.assertEqual(len(d["data"]["list"]), 12)

    def test_subbacias_tem_39_itens(self):
        d = json.loads((SAMPLES / "funceme-chuva-subbacias-dia-2026-04-15.json").read_text())
        self.assertEqual(len(d["data"]["list"]), 39)

    def test_chuva_diaria_tem_npostos_mas_mensal_nao(self):
        diaria = json.loads((SAMPLES / "funceme-chuva-regioes-dia-2026-04-15.json").read_text())
        mensal = json.loads((SAMPLES / "funceme-chuva-regioes-mes-2026-04.json").read_text())
        self.assertIn("npostos", diaria["data"]["list"][0])
        self.assertNotIn("npostos", mensal["data"]["list"][0])

    def test_nenhum_id_se_repete_nas_regioes(self):
        d = json.loads((SAMPLES / "funceme-chuva-regioes-dia-2026-04-15.json").read_text())
        ids = [item["id"] for item in d["data"]["list"]]
        self.assertEqual(len(ids), len(set(ids)))


if __name__ == "__main__":
    unittest.main()
