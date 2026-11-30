"""Coleta diária: últimos JANELA_DIAS dias de todos os açudes (se autocura
de falhas recentes) + o mês atual de chuva (regiões e sub-bacias, sempre
sobrescrito, porque o mês em andamento ainda está incompleto).

Rodado pelo GitHub Actions todo dia às 23h BRT — ver
.github/workflows/coleta-diaria.yml.
"""
import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coletor import funceme  # noqa: E402
from coletor.historico import baixar_historico  # noqa: E402
from coletor.retry import com_repeticao  # noqa: E402

JANELA_DIAS = 10
ACUDES_PATH = Path("data/acudes.json")

if __name__ == "__main__":
    hoje = date.today()
    acudes = json.loads(ACUDES_PATH.read_text(encoding="utf-8"))
    data_ini = (hoje - timedelta(days=JANELA_DIAS)).isoformat()

    print(f"Açudes: baixando {data_ini} até {hoje.isoformat()} ({len(acudes)} açudes)...")
    baixar_historico(acudes, data_ini=data_ini, data_fim=hoje.isoformat())

    for produto in ("regioes", "sub-bacias"):
        print(f"Chuva: atualizando {produto} de {hoje.year}-{hoje.month:02d}...")
        resposta = com_repeticao(lambda: funceme.get_chuva_mensal(produto, hoje.year, hoje.month))
        caminho = Path(f"data/raw/funceme/mensal/{produto}/{hoje.year}-{hoje.month:02d}.json")
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")

    print("Coleta diária concluída.")
