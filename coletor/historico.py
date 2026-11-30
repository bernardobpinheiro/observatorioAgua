"""Coletor da série histórica de açudes, com cache em disco, pausa entre
requisições, nova tentativa em caso de falha e retomada de onde parou.
"""
import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from . import portal_hidrologico as portal
from .retry import com_repeticao

RAW_SERIE_DIR = Path("data/raw/portal/serie")
LOG_PADRAO = Path("data/raw/execucoes_coleta.jsonl")
PAUSA_SEGUNDOS = 1.5
DIAS_POR_BLOCO_PADRAO = 365 * 5


def gerar_blocos(data_ini: str, data_fim: str, dias_por_bloco: int = DIAS_POR_BLOCO_PADRAO):
    """Quebra um intervalo de datas em blocos menores (data_ini, data_fim),
    cada um com no máximo `dias_por_bloco` dias, ambos os limites inclusive.

    Blocos menores evitam respostas grandes demais ou timeout numa única
    chamada ao baixar vários anos de uma vez (ex.: dez anos de histórico).
    """
    inicio = date.fromisoformat(data_ini)
    fim = date.fromisoformat(data_fim)
    if inicio > fim:
        raise ValueError(f"data_ini ({data_ini}) é depois de data_fim ({data_fim})")

    blocos = []
    cursor = inicio
    while cursor <= fim:
        fim_bloco = min(cursor + timedelta(days=dias_por_bloco - 1), fim)
        blocos.append((cursor.isoformat(), fim_bloco.isoformat()))
        cursor = fim_bloco + timedelta(days=1)
    return blocos


def _caminho_cache(reservatorio_id: int, data_ini: str, data_fim: str) -> Path:
    pasta = RAW_SERIE_DIR / str(reservatorio_id)
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / f"{data_ini}_{data_fim}.json"


def baixar_serie(reservatorio_id: int, data_ini: str, data_fim: str) -> dict:
    """Baixa a série de um açude num intervalo, ou lê do cache se já existir.

    O arquivo em cache é o próprio dado original da API (sem alterações).
    Se ele já existe, a função retoma sem baixar nem pausar de novo — isso
    é o que garante que rodar a coleta duas vezes não duplica trabalho.
    """
    caminho = _caminho_cache(reservatorio_id, data_ini, data_fim)
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))

    resposta = com_repeticao(lambda: portal.get_serie(reservatorio_id, data_ini, data_fim))
    caminho.write_text(json.dumps(resposta, ensure_ascii=False), encoding="utf-8")
    time.sleep(PAUSA_SEGUNDOS)
    return resposta


def baixar_historico(
    acudes: list[dict],
    data_ini: str,
    data_fim: str,
    log_path: Path = LOG_PADRAO,
    dias_por_bloco: int = DIAS_POR_BLOCO_PADRAO,
) -> None:
    """Baixa o histórico de uma lista de açudes entre data_ini e data_fim,
    em blocos de `dias_por_bloco` dias, registrando cada bloco em
    `log_path` (uma linha JSON por açude/bloco: sucesso/falha e nº de linhas).
    """
    blocos = gerar_blocos(data_ini, data_fim, dias_por_bloco)
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("a", encoding="utf-8") as log:
        for acude in acudes:
            for bloco_ini, bloco_fim in blocos:
                registro = {
                    "acude_id": acude["id"],
                    "nome": acude["nome"],
                    "data_ini": bloco_ini,
                    "data_fim": bloco_fim,
                    "coletado_em": datetime.now(timezone.utc).isoformat(),
                }
                try:
                    resposta = baixar_serie(acude["id"], bloco_ini, bloco_fim)
                    registro["sucesso"] = True
                    registro["linhas"] = len(resposta.get("data", {}).get("list", []))
                except Exception as e:
                    registro["sucesso"] = False
                    registro["erro"] = str(e)
                log.write(json.dumps(registro, ensure_ascii=False) + "\n")
