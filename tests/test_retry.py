import unittest

from coletor.funceme import ErroFunceme
from coletor.portal_hidrologico import ErroPortal
from coletor.retry import com_repeticao


class TestComRepeticao(unittest.TestCase):
    def test_retorna_o_resultado_quando_a_chamada_funciona_de_primeira(self):
        self.assertEqual(com_repeticao(lambda: 42), 42)

    def test_tenta_de_novo_apos_falha_transitoria_e_eventualmente_funciona(self):
        tentativas = {"n": 0}

        def chamada():
            tentativas["n"] += 1
            if tentativas["n"] < 3:
                raise ErroPortal("falha simulada")
            return "ok"

        resultado = com_repeticao(chamada, max_tentativas=3, espera_base_segundos=0.01)
        self.assertEqual(resultado, "ok")
        self.assertEqual(tentativas["n"], 3)

    def test_propaga_o_erro_apos_esgotar_as_tentativas(self):
        def chamada():
            raise ErroPortal("sempre falha")

        with self.assertRaises(ErroPortal):
            com_repeticao(chamada, max_tentativas=2, espera_base_segundos=0.01)

    def test_tambem_repete_erro_de_rede_de_outra_fonte(self):
        # regressão: com_repeticao precisa pegar qualquer ErroColeta, não
        # só ErroPortal — isso quebrou de verdade na Fase 4 quando a
        # chamada da Funceme em scripts/coletar_diario.py foi embrulhada
        # em com_repeticao mas ErroFunceme não era subclasse de ErroPortal.
        tentativas = {"n": 0}

        def chamada():
            tentativas["n"] += 1
            if tentativas["n"] < 2:
                raise ErroFunceme("timeout simulado")
            return "ok"

        resultado = com_repeticao(chamada, max_tentativas=2, espera_base_segundos=0.01)
        self.assertEqual(resultado, "ok")
        self.assertEqual(tentativas["n"], 2)

    def test_nao_repete_erros_que_nao_sao_de_rede(self):
        tentativas = {"n": 0}

        def chamada():
            tentativas["n"] += 1
            raise ValueError("formato inesperado, repetir não ajuda")

        with self.assertRaises(ValueError):
            com_repeticao(chamada, max_tentativas=3, espera_base_segundos=0.01)
        self.assertEqual(tentativas["n"], 1)


if __name__ == "__main__":
    unittest.main()
