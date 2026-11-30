"""Gera data/acudes.json a partir do snapshot mais recente do Portal Hidrológico.

O snapshot original é salvo sem alterações em data/raw/portal/snapshot/,
e a lista derivada (id, nome, município, bacia, capacidade, coordenadas)
fica em data/acudes.json.
"""
import json
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from coletor import portal_hidrologico as portal  # noqa: E402

RAW_SNAPSHOT_DIR = Path("data/raw/portal/snapshot")
SAIDA_ACUDES = Path("data/acudes.json")


def main(data_str: str | None = None) -> None:
    data_str = data_str or date.today().isoformat()
    snapshot = portal.get_snapshot(data_str)

    RAW_SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    caminho_raw = RAW_SNAPSHOT_DIR / f"{data_str}.json"
    caminho_raw.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")

    itens = snapshot["data"]["list"]
    acudes = sorted((portal.extrair_acude(item) for item in itens), key=lambda a: a["id"])

    SAIDA_ACUDES.write_text(json.dumps(acudes, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(acudes)} açudes salvos em {SAIDA_ACUDES} (snapshot bruto em {caminho_raw})")


if __name__ == "__main__":
    main()
