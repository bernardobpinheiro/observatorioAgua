"""Teste controlado do coletor com 3 açudes, antes de rodar para os 144.

Usa o mesmo intervalo de datas já validado na Fase 1 (ver docs/fontes.md),
para poder comparar o resultado com as amostras salvas em data/samples/.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coletor.historico import baixar_historico  # noqa: E402

ACUDES_TESTE = [
    {"id": 194, "nome": "Castanhão"},
    {"id": 9, "nome": "Orós"},
    {"id": 132, "nome": "Tijuquinha"},
]

if __name__ == "__main__":
    baixar_historico(ACUDES_TESTE, data_ini="2026-10-01", data_fim="2026-11-02")
    print("Concluído. Veja data/raw/portal/serie/ e data/raw/execucoes_coleta.jsonl")
