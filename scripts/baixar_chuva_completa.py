"""Baixa o histórico mensal completo de chuva (2002 até o mês atual) para
regiões hidrográficas e sub-bacias, usando o coletor em coletor/chuva_historico.py.
"""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coletor.chuva_historico import baixar_historico_chuva  # noqa: E402

ANO_INI = 2002
PRODUTOS = ["regioes", "sub-bacias"]

if __name__ == "__main__":
    hoje = date.today()
    print(f"Baixando chuva mensal de {ANO_INI}-01 até {hoje.year}-{hoje.month:02d}...")
    baixar_historico_chuva(PRODUTOS, ano_ini=ANO_INI, ano_fim=hoje.year, mes_fim=hoje.month)
    print("Concluído. Veja data/raw/execucoes_coleta.jsonl para o resumo.")
