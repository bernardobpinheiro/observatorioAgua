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


def _data_fim_do_arquivo(caminho: Path) -> str:
    """Extrai o `data_fim` do nome `{data_ini}_{data_fim}.json`, pra poder
    ordenar os blocos do mais antigo pro mais recente. Nomes que não
    seguem esse padrão (ex.: fixtures de teste) ordenam por último.
    """
    partes = caminho.stem.split("_")
    return partes[-1] if len(partes) == 2 else f"9999-99-99-{caminho.stem}"


def ler_medicoes(diretorio_serie: Path, capacidades: dict[int, float]) -> list[dict]:
    """Monta a tabela medicoes a partir de data/raw/portal/serie/{id}/*.json.

    `capacidades` é um dict acude_id -> capacidade_hm3 (vem de ler_acudes),
    usado para calcular volume_perc e acima_capacidade.

    Blocos de datas podem se sobrepor — tanto por acidente (um teste
    manual antigo cobrindo o mesmo dia que um bloco da coleta completa)
    quanto por desenho (a coleta diária re-baixa uma janela de dias
    recentes todo dia, de propósito, pra se autocurar de falhas).

    Confirmado na prática (Fase 4): a fonte pode revisar um valor já
    publicado de um dia recente entre uma coleta e outra. Por isso, uma
    divergência real entre blocos não é tratada como erro fatal — o
    bloco com o `data_fim` mais recente vence (ele foi baixado depois,
    então reflete a versão mais atual que a fonte publicou daquele dia).
    """
    vistas: dict[tuple[int, str], dict] = {}
    revisoes = 0
    for pasta_acude in sorted(p for p in diretorio_serie.iterdir() if p.is_dir()):
        acude_id = int(pasta_acude.name)
        capacidade = capacidades.get(acude_id)
        arquivos = sorted(pasta_acude.glob("*.json"), key=_data_fim_do_arquivo)
        for arquivo in arquivos:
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
                if anterior is not None and (
                    anterior["volume_hm3"] != linha["volume_hm3"]
                    or anterior["nivel_m"] != linha["nivel_m"]
                ):
                    revisoes += 1
                # sempre sobrescreve: como os arquivos são processados em
                # ordem de data_fim, o último valor gravado é o mais recente.
                vistas[chave] = linha
    if revisoes:
        print(
            f"AVISO: {revisoes} leitura(s) de medicoes revisada(s) pela fonte "
            "entre coletas (valor da coleta mais recente foi usado)"
        )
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
