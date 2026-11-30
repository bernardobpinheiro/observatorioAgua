"""Exceção base para falhas de rede/HTTP transitórias de qualquer fonte
— é o que coletor/retry.py::com_repeticao usa para decidir o que vale
tentar de novo, sem precisar saber qual fonte específica falhou.
"""


class ErroColeta(Exception):
    """Falha de rede/HTTP ao falar com uma fonte de dados (transitória)."""
