import json
import unittest
from pathlib import Path

from coletor import portal_hidrologico as portal

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


class TestExtrairAcude(unittest.TestCase):
    def setUp(self):
        snapshot = json.loads(
            (SAMPLES / "portal-niveis-2026-11-02.json").read_text(encoding="utf-8")
        )
        self.itens = snapshot["data"]["list"]

    def test_extrai_os_144_acudes_do_snapshot(self):
        acudes = [portal.extrair_acude(i) for i in self.itens]
        self.assertEqual(len(acudes), 144)

    def test_ids_nao_se_repetem(self):
        ids = [portal.extrair_acude(i)["id"] for i in self.itens]
        self.assertEqual(len(ids), len(set(ids)))

    def test_nenhum_campo_chave_fica_nulo(self):
        acudes = [portal.extrair_acude(i) for i in self.itens]
        campos = ("nome", "municipio", "bacia", "capacidade_hm3", "latitude", "longitude")
        for acude in acudes:
            for campo in campos:
                self.assertIsNotNone(acude[campo], f"{campo} não deveria ser nulo")

    def test_campos_do_castanhao(self):
        item = next(i for i in self.itens if i["reservatorio"]["id"] == 194)
        acude = portal.extrair_acude(item)
        self.assertEqual(acude["nome"], "Castanhão")
        self.assertEqual(acude["municipio"], "Alto Santo")
        self.assertEqual(acude["bacia"], "Médio Jaguaribe")
        self.assertEqual(acude["capacidade_hm3"], 6700.0)

    def test_campos_do_oros(self):
        item = next(i for i in self.itens if i["reservatorio"]["id"] == 9)
        acude = portal.extrair_acude(item)
        self.assertEqual(acude["nome"], "Orós")
        self.assertEqual(acude["bacia"], "Alto Jaguaribe")
        # Capacidade revisada por batimetria (ver docs/fontes.md) — não é a
        # mesma do ANA/Dnocs (1940.0, valor de projeto antigo).
        self.assertEqual(acude["capacidade_hm3"], 1752.36)


if __name__ == "__main__":
    unittest.main()
