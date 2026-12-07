import json
import tempfile
import unittest
from pathlib import Path

from processamento import ler_raw as ler

SAMPLES = Path(__file__).resolve().parent.parent / "data" / "samples"


class TestLerAcudes(unittest.TestCase):
    def test_le_144_acudes_com_ano_de_construcao(self):
        acudes = ler.ler_acudes(SAMPLES / "portal-niveis-2026-11-02.json")
        self.assertEqual(len(acudes), 144)
        arneiroz = next(a for a in acudes if a["id"] == 240)
        self.assertEqual(arneiroz["ano_construcao"], 2004)
        self.assertEqual(arneiroz["bacia"], "Alto Jaguaribe")


class TestLerMedicoes(unittest.TestCase):
    def _escrever_serie(self, pasta: Path, acude_id: int, nome_arquivo: str, dias: list[dict]):
        pasta_acude = pasta / str(acude_id)
        pasta_acude.mkdir(parents=True, exist_ok=True)
        conteudo = {"data": {"list": dias}, "meta": {}}
        (pasta_acude / nome_arquivo).write_text(json.dumps(conteudo), encoding="utf-8")

    def test_calcula_volume_perc_e_acima_capacidade(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            self._escrever_serie(
                pasta,
                194,
                "bloco1.json",
                [{"data": "2026-01-01", "nivel": 90.0, "volume": 7000.0, "volume_perc": 104.47}],
            )
            medicoes = ler.ler_medicoes(pasta, capacidades={194: 6700.0})
            self.assertEqual(len(medicoes), 1)
            linha = medicoes[0]
            self.assertAlmostEqual(linha["volume_perc"], 7000.0 / 6700.0 * 100)
            self.assertTrue(linha["acima_capacidade"])

    def test_unifica_duplicata_identica_de_blocos_sobrepostos(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            dia = {"data": "2026-01-01", "nivel": 90.0, "volume": 150.0, "volume_perc": 84.0}
            self._escrever_serie(pasta, 1, "bloco1.json", [dia])
            self._escrever_serie(pasta, 1, "bloco2.json", [dia])
            medicoes = ler.ler_medicoes(pasta, capacidades={1: 178.13})
            self.assertEqual(len(medicoes), 1)

    def test_conflito_real_entre_blocos_usa_o_valor_do_bloco_mais_recente(self):
        # a fonte pode revisar um dia recente entre uma coleta diária e
        # outra — o bloco com data_fim mais recente (nome do arquivo)
        # é tratado como a versão mais atual, não como erro fatal.
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            self._escrever_serie(
                pasta, 1, "2025-12-20_2026-01-01.json",
                [{"data": "2026-01-01", "nivel": 90.0, "volume": 150.0, "volume_perc": 84.0}],
            )
            self._escrever_serie(
                pasta, 1, "2025-12-25_2026-01-05.json",
                [{"data": "2026-01-01", "nivel": 91.0, "volume": 151.0, "volume_perc": 84.5}],
            )
            medicoes = ler.ler_medicoes(pasta, capacidades={1: 178.13})
            self.assertEqual(len(medicoes), 1)
            self.assertEqual(medicoes[0]["nivel_m"], 91.0)
            self.assertEqual(medicoes[0]["volume_hm3"], 151.0)

    def test_ordena_pelo_data_fim_nao_pela_ordem_alfabetica_do_nome_inteiro(self):
        # Bloco largo (Jan a Abr) vs. bloco estreito dentro dele (só
        # Março): por ordem alfabética do nome inteiro (que compara
        # data_ini primeiro), o largo vem antes do estreito. Mas pelo
        # data_fim, é o estreito que termina antes. Se a função usasse
        # ordem alfabética simples, o valor do bloco largo "venceria"
        # por engano; usando data_fim, é o valor do bloco largo que
        # deve vencer mesmo assim — porque ele é o único cujo data_fim
        # é realmente o mais recente dos dois.
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            self._escrever_serie(
                pasta, 1, "2026-01-01_2026-04-01.json",  # data_fim mais recente
                [{"data": "2026-02-01", "nivel": 99.0, "volume": 999.0, "volume_perc": 99.0}],
            )
            self._escrever_serie(
                pasta, 1, "2026-03-01_2026-03-10.json",  # data_fim mais antigo
                [{"data": "2026-02-01", "nivel": 1.0, "volume": 1.0, "volume_perc": 1.0}],
            )
            medicoes = ler.ler_medicoes(pasta, capacidades={1: 178.13})
            self.assertEqual(medicoes[0]["nivel_m"], 99.0)


class TestLerChuvaMensal(unittest.TestCase):
    def _copiar_amostra_com_nome_certo(self, origem: Path, pasta_destino: Path, ano_mes: str):
        pasta_destino.mkdir(parents=True, exist_ok=True)
        conteudo = json.loads(origem.read_text(encoding="utf-8"))
        (pasta_destino / f"{ano_mes}.json").write_text(json.dumps(conteudo), encoding="utf-8")

    def test_regioes_nao_tem_coluna_npostos(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            self._copiar_amostra_com_nome_certo(
                SAMPLES / "funceme-chuva-regioes-mes-2026-04.json", pasta, "2026-04"
            )
            linhas = ler.ler_chuva_mensal(pasta, "regiao_id", incluir_npostos=False)
            self.assertEqual(len(linhas), 12)
            self.assertNotIn("npostos", linhas[0])
            self.assertIn("regiao_id", linhas[0])
            self.assertEqual(linhas[0]["ano"], 2026)
            self.assertEqual(linhas[0]["mes"], 4)

    def test_subbacias_tem_coluna_npostos(self):
        with tempfile.TemporaryDirectory() as tmp:
            pasta = Path(tmp)
            self._copiar_amostra_com_nome_certo(
                SAMPLES / "funceme-chuva-subbacias-dia-2026-04-15.json", pasta, "2026-04"
            )
            linhas = ler.ler_chuva_mensal(pasta, "subbacia_id", incluir_npostos=True)
            self.assertIn("npostos", linhas[0])
            self.assertIn("subbacia_id", linhas[0])


class TestLerExecucoes(unittest.TestCase):
    def test_normaliza_linha_de_acude_e_de_chuva(self):
        with tempfile.TemporaryDirectory() as tmp:
            caminho = Path(tmp) / "execucoes.jsonl"
            linhas_brutas = [
                {
                    "acude_id": 194, "nome": "Castanhão",
                    "data_ini": "2002-01-01", "data_fim": "2006-12-30",
                    "coletado_em": "2026-11-30T12:00:00+00:00",
                    "sucesso": True, "linhas": 1826,
                },
                {
                    "fonte": "funceme", "produto": "regioes", "ano": 2026, "mes": 4,
                    "coletado_em": "2026-11-30T12:00:00+00:00",
                    "sucesso": True, "linhas": 12,
                },
            ]
            caminho.write_text(
                "\n".join(json.dumps(linha) for linha in linhas_brutas), encoding="utf-8"
            )
            execucoes = ler.ler_execucoes(caminho)

        self.assertEqual(execucoes[0]["fonte"], "portal_hidrologico")
        self.assertEqual(execucoes[0]["entidade"], "194")
        self.assertEqual(execucoes[0]["periodo_ini"], "2002-01-01")

        self.assertEqual(execucoes[1]["fonte"], "funceme")
        self.assertEqual(execucoes[1]["entidade"], "regioes")
        self.assertEqual(execucoes[1]["periodo_ini"], "2026-04-01")
        self.assertEqual(execucoes[1]["periodo_fim"], "2026-04-30")


if __name__ == "__main__":
    unittest.main()
