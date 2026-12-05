"""
Genera enlaces/enlaces_wikidata.ttl (owl:sameAs entre GameGraph y Wikidata).
Uso:  python src/generar_enlaces.py      (requiere conexión a internet)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gamegraph.enlaces import generar  # noqa: E402

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    generar()
