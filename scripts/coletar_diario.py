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
from coletor.erros import ErroColeta  # noqa: E402
from coletor.historico import baixar_historico  # noqa: E402
from coletor.retry import com_repeticao  # noqa: E402

JANELA_DIAS = 10
ACUDES_PATH = Path("data/acudes.json")

if __name__ == "__main__":
    hoje = date.today()
    acudes = json.loads(ACUDES_PATH.read_text(encoding="utf-8"))
    data_ini = (hoje - timedelta(days=JANELA_DIAS)).isoformat()

    # Açudes são a parte essencial — se isso falhar, o script deve
    # falhar visivelmente, não comitar dado parcial.
    print(f"Açudes: baixando {data_ini} até {hoje.isoformat()} ({len(acudes)} açudes)...", flush=True)
    baixar_historico(acudes, data_ini=data_ini, data_fim=hoje.isoformat())

    # Chuva é "melhor esforço": se a Funceme estiver instável, isso não
    # deve jogar fora a coleta de açudes que já funcionou (visto na
    # prática: a Funceme falhou repetidamente num dia em que o Portal
    # Hidrológico funcionou sem problema).
    for produto in ("regioes", "sub-bacias"):
        print(f"Chuva: atualizando {produto} de {hoje.year}-{hoje.month:02d}...", flush=True)
        try:
            resposta = com_repeticao(
                lambda produto=produto: funceme.get_chuva_mensal(produto, hoje.year, hoje.month),
                max_tentativas=4,
                espera_base_segundos=3.0,
            )
        except ErroColeta as e:
            print(f"AVISO: não consegui atualizar a chuva de {produto} hoje: {e}", flush=True)
            continue
        caminho = Path(f"data/raw/funceme/mensal/{produto}/{hoje.year}-{hoje.month:02d}.json")
        caminho.parent.mkdir(parents=True, exist_ok=True)
        caminho.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")

    print("Coleta diária concluída.", flush=True)
