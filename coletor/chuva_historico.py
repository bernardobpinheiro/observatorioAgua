"""Coletor da série histórica mensal de chuva (regiões e sub-bacias), com
cache em disco, pausa entre requisições, nova tentativa em caso de falha e
retomada de onde parou — mesmo padrão de coletor/historico.py.

Mensal (não diário) porque já vem com `normal`/`desvio` prontos (útil para
a Fase 6) e porque o dado diário mais recente é preliminar até `npostos`
estabilizar (ver docs/fontes.md) — não um limite da API.
"""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from . import funceme
from .retry import com_repeticao

RAW_CHUVA_DIR = Path("data/raw/funceme/mensal")
LOG_PADRAO = Path("data/raw/execucoes_coleta.jsonl")
PAUSA_SEGUNDOS = 1.5


def _caminho_cache(produto: str, ano: int, mes: int) -> Path:
    pasta = RAW_CHUVA_DIR / produto
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / f"{ano}-{mes:02d}.json"


def baixar_mes(produto: str, ano: int, mes: int) -> dict:
    """Baixa a chuva mensal de um produto/ano/mês, ou lê do cache se já existir."""
    caminho = _caminho_cache(produto, ano, mes)
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))

    resposta = com_repeticao(lambda: funceme.get_chuva_mensal(produto, ano, mes))
    caminho.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")
    time.sleep(PAUSA_SEGUNDOS)
    return resposta


def gerar_meses(ano_ini: int, ano_fim: int, mes_fim: int):
    """Gera (ano, mes) de janeiro de `ano_ini` até `mes_fim` de `ano_fim`."""
    for ano in range(ano_ini, ano_fim + 1):
        ultimo_mes = mes_fim if ano == ano_fim else 12
        for mes in range(1, ultimo_mes + 1):
            yield ano, mes


def baixar_historico_chuva(
    produtos: list[str], ano_ini: int, ano_fim: int, mes_fim: int, log_path: Path = LOG_PADRAO
) -> None:
    """Baixa a chuva mensal de cada produto (ex.: "regioes", "sub-bacias")
    entre ano_ini/janeiro e ano_fim/mes_fim, registrando cada mês no log.
    """
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        for produto in produtos:
            for ano, mes in gerar_meses(ano_ini, ano_fim, mes_fim):
                registro = {
                    "fonte": "funceme",
                    "produto": produto,
                    "ano": ano,
                    "mes": mes,
                    "coletado_em": datetime.now(timezone.utc).isoformat(),
                }
                try:
                    resposta = baixar_mes(produto, ano, mes)
                    registro["sucesso"] = True
                    registro["linhas"] = len(resposta.get("data", {}).get("list", []))
                except Exception as e:
                    registro["sucesso"] = False
                    registro["erro"] = str(e)
                log.write(json.dumps(registro, ensure_ascii=False) + "\n")
