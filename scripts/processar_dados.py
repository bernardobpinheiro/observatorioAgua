"""Gera os Parquet em data/processed/ a partir do que está em data/raw/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from processamento.transformar import gerar_tudo  # noqa: E402

if __name__ == "__main__":
    resultado = gerar_tudo()
    for tabela, linhas in resultado.items():
        print(f"{tabela}: {linhas} linhas")
