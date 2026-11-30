"""Repetição com espera para chamadas que podem falhar de forma transitória
(rede instável, timeout do portal) — não para erros que uma nova tentativa
não resolveria, como uma resposta com formato inesperado.
"""
import time
from typing import Callable, TypeVar

from .erros import ErroColeta

T = TypeVar("T")


def com_repeticao(
    chamada: Callable[[], T],
    max_tentativas: int = 3,
    espera_base_segundos: float = 1.0,
) -> T:
    """Executa `chamada()`, tentando de novo se ela levantar `ErroColeta`
    (ou qualquer subclasse — `ErroPortal`, `ErroFunceme`).

    Decisões que ficam para você (há mais de uma abordagem válida):
    - Quanto esperar entre uma tentativa e outra: um valor fixo
      (`espera_base_segundos`) ou crescente (ex.: dobrar a cada tentativa —
      "exponential backoff")?
    - Se todas as `max_tentativas` falharem, o erro deve propagar
      (falha visível) em vez de ser engolido em silêncio — ver o risco
      documentado no SPEC.md sobre o coletor precisar falhar de forma visível.
    - Só `ErroColeta` deveria entrar nessa repetição; qualquer outra
      exceção (ex.: `json.JSONDecodeError`, se o formato da resposta mudar)
      indica um problema que tentar de novo não resolve — deixe propagar
      na primeira ocorrência.
    """
    for tentativa in range(1, max_tentativas + 1):
        try:
            return chamada()
        except ErroColeta:
            if tentativa == max_tentativas:
                raise
            time.sleep(espera_base_segundos * 2 ** (tentativa - 1))
