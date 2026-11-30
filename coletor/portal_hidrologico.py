"""Cliente do Portal Hidrológico do Ceará (Cogerh/Funceme).

Endpoint não documentado publicamente, encontrado por inspeção manual
(DevTools -> Network). Ver docs/fontes.md para o registro completo da
validação feita na Fase 1.
"""
import json
import ssl
import urllib.error
import urllib.request

import certifi

from .erros import ErroColeta

BASE_URL = "https://www.hidro.ce.gov.br"
TIMEOUT_SEGUNDOS = 15
USER_AGENT = "observatorio-agua-ce (coleta de dados publicos, uso nao comercial)"

# O Python instalado via python.org no macOS não usa o cacert do sistema,
# então sem isso o SSL falha com CERTIFICATE_VERIFY_FAILED mesmo com a URL
# correta. certifi traz o bundle de CAs raiz.
_CONTEXTO_SSL = ssl.create_default_context(cafile=certifi.where())


class ErroPortal(ErroColeta):
    """Falha de rede/HTTP ao falar com o Portal Hidrológico (transitória)."""


def _buscar_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(
            req, timeout=TIMEOUT_SEGUNDOS, context=_CONTEXTO_SSL
        ) as resp:
            corpo = resp.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError) as e:
        raise ErroPortal(f"falha ao buscar {url}: {e}") from e
    return json.loads(corpo)


def get_snapshot(data: str) -> dict:
    """Snapshot de todos os reservatórios monitorados numa data (YYYY-MM-DD)."""
    return _buscar_json(f"{BASE_URL}/reservatorio-nivel?data={data}")


def get_serie(reservatorio_id: int, data_ini: str, data_fim: str) -> dict:
    """Série histórica diária de um reservatório entre duas datas (YYYY-MM-DD)."""
    url = (
        f"{BASE_URL}/reservatorio-series?reservatorio_id={reservatorio_id}"
        f"&data_ini={data_ini}&data_fim={data_fim}"
    )
    return _buscar_json(url)


def extrair_acude(item: dict) -> dict:
    """Extrai os campos da lista mestre de açudes a partir de um item do snapshot."""
    r = item["reservatorio"]
    return {
        "id": r["id"],
        "nome": r["nome"],
        "municipio": r["municipio"],
        "bacia": r["regiao_hidrografica"],
        "capacidade_hm3": r["capacidade"],
        "latitude": r["latitude"],
        "longitude": r["longitude"],
    }
