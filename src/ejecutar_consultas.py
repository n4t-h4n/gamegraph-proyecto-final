"""
Ejecuta las consultas SPARQL de la carpeta consultas/ sobre el grafo GameGraph.
Uso:  python src/ejecutar_consultas.py        -> todas
      python src/ejecutar_consultas.py 4 6    -> solo la 04 y la 06
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rdflib import URIRef  # noqa: E402
from gamegraph import grafo  # noqa: E402
from gamegraph.config import CONSULTAS  # noqa: E402


def mostrar(g, archivo):
    texto = archivo.read_text(encoding="utf-8")
    meta = dict(re.findall(r"^# (\w+): (.*)$", texto, re.M))
    print("=" * 100)
    print(f" {archivo.name}  |  {meta.get('Titulo', '')}")
    print(f" Técnicas: {meta.get('Tecnicas', '')}")
    print("=" * 100)
    r = g.query(texto)
    if r.type == "ASK":
        print(f"Resultado ASK: {r.askAnswer}\n")
        return
    if r.type == "CONSTRUCT":
        r.graph.bind("schema", "https://schema.org/")
        r.graph.bind("gg", "http://gamegraph.org/ontologia#")
        r.graph.bind("wd", "http://www.wikidata.org/entity/")
        lineas = r.graph.serialize(format="turtle").splitlines()
        print("\n".join(lineas[:22]))
        print(f"... ({len(r.graph)} triples generados)\n")
        return
    cab = [str(v) for v in r.vars]
    filas = [[g.namespace_manager.normalizeUri(x) if isinstance(x, URIRef) else ("-" if x is None else str(x))
              for x in f] for f in r]
    anchos = [min(48, max(len(c), *(len(f[i]) for f in filas))) if filas else len(c) for i, c in enumerate(cab)]
    print("  ".join(c.ljust(a) for c, a in zip(cab, anchos)))
    print("-" * (sum(anchos) + 2 * len(anchos)))
    for f in filas:
        print("  ".join(v[:a].ljust(a) for v, a in zip(f, anchos)))
    print(f"({len(filas)} filas)\n")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    g = grafo.cargar()
    numeros = {n.zfill(2) for n in sys.argv[1:]}
    for archivo in sorted(CONSULTAS.glob("*.rq")):
        if not numeros or archivo.name[:2] in numeros:
            mostrar(g, archivo)
