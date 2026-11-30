"""Cliente da API de chuva da Funceme (regiões hidrográficas e sub-bacias).

Endpoint não documentado publicamente, igual ao Portal Hidrológico — ver
docs/fontes.md para o registro completo da validação feita na Fase 1.
"""
import json
import ssl
import urllib.error
import urllib.request

import certifi

from .erros import ErroColeta

BASE_URL = "https://api1.funceme.br/rpc/v1/calendario"
TIMEOUT_SEGUNDOS = 15
USER_AGENT = "observatorio-agua-ce (coleta de dados publicos, uso nao comercial)"

_CONTEXTO_SSL = ssl.create_default_context(cafile=certifi.where())


class ErroFunceme(ErroColeta):
    """Falha de rede/HTTP ao falar com a API da Funceme (transitória)."""


def _buscar_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(
            req, timeout=TIMEOUT_SEGUNDOS, context=_CONTEXTO_SSL
        ) as resp:
            corpo = resp.read().decode("utf-8")
    except (urllib.error.URLError, TimeoutError) as e:
        raise ErroFunceme(f"falha ao buscar {url}: {e}") from e
    return json.loads(corpo)


def get_chuva_mensal(produto: str, ano: int, mes: int) -> dict:
    """Chuva acumulada do mês (com normal/desvio) por `produto`
    ("regioes" ou "sub-bacias")."""
    url = f"{BASE_URL}?produto={produto}&periodo=mes&metrica=media&ano={ano}&mes={mes}"
    return _buscar_json(url)


def get_chuva_diaria(produto: str, ano: int, mes: int, dia: int) -> dict:
    """Chuva de um dia específico por `produto` (sem normal/desvio,
    mas com `npostos` — ver ressalva sobre dados preliminares em docs/fontes.md)."""
    url = (
        f"{BASE_URL}?produto={produto}&periodo=dia&metrica=media"
        f"&ano={ano}&mes={mes}&dia={dia}"
    )
    return _buscar_json(url)
