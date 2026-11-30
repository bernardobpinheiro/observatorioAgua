"""Baixa o histórico completo (desde 2002-01-01) dos 144 açudes listados
em data/acudes.json, em blocos de 5 anos.

2002-01-01 foi escolhido por ser o início real confirmado da série do
Portal Hidrológico (testado com o Castanhão) e por coincidir com o início
do histórico de chuva da Funceme já validado na Fase 1 — ver docs/fontes.md.
Açudes construídos depois de 2002 simplesmente recebem lista vazia nos
blocos anteriores à construção (comportamento confirmado da API, não é erro).
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coletor.historico import baixar_historico  # noqa: E402

DATA_INI = "2002-01-01"
ACUDES_PATH = Path("data/acudes.json")

if __name__ == "__main__":
    acudes = json.loads(ACUDES_PATH.read_text(encoding="utf-8"))
    data_fim = date.today().isoformat()
    print(f"Baixando {len(acudes)} açudes de {DATA_INI} até {data_fim}...")
    baixar_historico(acudes, data_ini=DATA_INI, data_fim=data_fim)
    print("Concluído. Veja data/raw/execucoes_coleta.jsonl para o resumo.")
