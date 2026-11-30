"""Lê os arquivos originais em data/raw/ e monta as linhas de cada tabela
processada, conforme o esquema definido em docs/esquema.md.

Funções puras (sem rede, sem escrever nada) — recebem caminhos e devolvem
listas de dicts, pra poderem ser testadas com fixtures pequenas.
"""
import calendar
import json
from pathlib import Path


def ler_acudes(caminho_snapshot: Path) -> list[dict]:
    """Monta a tabela acudes a partir de um snapshot bruto do Portal
    Hidrológico (data/raw/portal/snapshot/AAAA-MM-DD.json)."""
    dados = json.loads(caminho_snapshot.read_text(encoding="utf-8"))
    linhas = []
    for item in dados["data"]["list"]:
        r = item["reservatorio"]
        linhas.append(
            {
                "id": r["id"],
                "nome": r["nome"],
                "municipio": r["municipio"],
                "bacia": r["regiao_hidrografica"],
                "capacidade_hm3": r["capacidade"],
                "latitude": r["latitude"],
                "longitude": r["longitude"],
                "ano_construcao": r.get("ano_construcao"),
            }
        )
    return linhas


def ler_medicoes(diretorio_serie: Path, capacidades: dict[int, float]) -> list[dict]:
    """Monta a tabela medicoes a partir de data/raw/portal/serie/{id}/*.json.

    `capacidades` é um dict acude_id -> capacidade_hm3 (vem de ler_acudes),
    usado para calcular volume_perc e acima_capacidade.

    Blocos de datas podem se sobrepor (ex.: um teste manual antigo e um
    bloco da coleta completa cobrindo o mesmo dia) — linhas duplicadas com
    os mesmos valores são silenciosamente unificadas; valores diferentes
    para o mesmo açude+data são um erro real, não uma duplicata, e
    interrompem a leitura em vez de escolher um dos dois arbitrariamente.
    """
    vistas: dict[tuple[int, str], dict] = {}
    for pasta_acude in sorted(p for p in diretorio_serie.iterdir() if p.is_dir()):
        acude_id = int(pasta_acude.name)
        capacidade = capacidades.get(acude_id)
        for arquivo in sorted(pasta_acude.glob("*.json")):
            dados = json.loads(arquivo.read_text(encoding="utf-8"))
            for dia in dados["data"]["list"]:
                chave = (acude_id, dia["data"])
                linha = {
                    "acude_id": acude_id,
                    "data": dia["data"],
                    "nivel_m": dia["nivel"],
                    "volume_hm3": dia["volume"],
                    "volume_perc_fonte": dia["volume_perc"],
                    "volume_perc": (
                        dia["volume"] / capacidade * 100 if capacidade else None
                    ),
                    "acima_capacidade": (
                        dia["volume"] > capacidade if capacidade else None
                    ),
                }
                anterior = vistas.get(chave)
                if anterior is not None:
                    if (
                        anterior["volume_hm3"] != linha["volume_hm3"]
                        or anterior["nivel_m"] != linha["nivel_m"]
                    ):
                        raise ValueError(
                            f"conflito real para açude {acude_id} em {dia['data']}: "
                            f"{anterior} != {linha} (blocos de datas discordam, "
                            "não é uma duplicata inofensiva)"
                        )
                    continue
                vistas[chave] = linha
    return list(vistas.values())


def ler_chuva_mensal(
    diretorio_produto: Path, coluna_id: str, incluir_npostos: bool
) -> list[dict]:
    """Monta chuva_regiao ou chuva_subbacia a partir de
    data/raw/funceme/mensal/{regioes|sub-bacias}/AAAA-MM.json.

    `incluir_npostos` existe porque só sub-bacias traz esse campo no
    modo mensal — ver docs/esquema.md.
    """
    linhas = []
    for arquivo in sorted(diretorio_produto.glob("*.json")):
        ano_str, mes_str = arquivo.stem.split("-")
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        for item in dados["data"]["list"]:
            linha = {
                coluna_id: item["id"],
                "nome": item["nome"],
                "ano": int(ano_str),
                "mes": int(mes_str),
                "chuva_mm": item["observado"],
                "normal_mm": item["normal"],
                "desvio_mm": item["desvio"],
                "min_historico_mm": item["min"],
                "max_historico_mm": item["max"],
            }
            if incluir_npostos:
                linha["npostos"] = item.get("npostos")
            linhas.append(linha)
    return linhas


def ler_execucoes(caminho_log: Path) -> list[dict]:
    """Normaliza data/raw/execucoes_coleta.jsonl (dois formatos por fonte)
    no esquema único de execucoes_coleta."""
    linhas = []
    with caminho_log.open(encoding="utf-8") as f:
        for linha_bruta in f:
            r = json.loads(linha_bruta)
            if "acude_id" in r:
                entidade = str(r["acude_id"])
                periodo_ini, periodo_fim = r["data_ini"], r["data_fim"]
            else:
                ano, mes = r["ano"], r["mes"]
                ultimo_dia = calendar.monthrange(ano, mes)[1]
                entidade = r["produto"]
                periodo_ini = f"{ano:04d}-{mes:02d}-01"
                periodo_fim = f"{ano:04d}-{mes:02d}-{ultimo_dia:02d}"
            linhas.append(
                {
                    "fonte": "funceme" if "produto" in r else "portal_hidrologico",
                    "entidade": entidade,
                    "periodo_ini": periodo_ini,
                    "periodo_fim": periodo_fim,
                    "coletado_em": r["coletado_em"],
                    "sucesso": r["sucesso"],
                    "linhas": r.get("linhas"),
                    "erro": r.get("erro"),
                    "preliminar": None,
                }
            )
    return linhas
