"""
Construye docs/Informe_Final_GameGraph.pdf a partir de plantilla.html.
Las marcas {{RQ:NN}} y {{RES:NN}} se reemplazan por el código y el resultado REAL
de cada consulta SPARQL (se ejecutan en el momento), así el informe no puede
quedar desactualizado respecto del código.
Uso: python docs/informe/construir_informe.py <url_repositorio>
"""
import html
import re
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(RAIZ / "src"))
from rdflib import URIRef  # noqa: E402
from gamegraph import grafo  # noqa: E402
from gamegraph.config import CONSULTAS  # noqa: E402

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
G = grafo.cargar()


def codigo(n):
    f = next(CONSULTAS.glob(f"{n}_*.rq"))
    texto = "\n".join(l for l in f.read_text(encoding="utf-8").splitlines() if not l.startswith("# "))
    return f'<pre class="code">{html.escape(texto.strip())}</pre>'


def resultado(n, max_filas=10):
    f = next(CONSULTAS.glob(f"{n}_*.rq"))
    r = G.query(f.read_text(encoding="utf-8"))
    if r.type == "ASK":
        return f'<p class="res">Resultado: <b>{"true (verdadero)" if r.askAnswer else "false"}</b></p>'
    if r.type == "CONSTRUCT":
        r.graph.bind("schema", "https://schema.org/")
        r.graph.bind("gg", "http://gamegraph.org/ontologia#")
        r.graph.bind("wd", "http://www.wikidata.org/entity/")
        lineas = r.graph.serialize(format="turtle").splitlines()
        cuerpo = "\n".join(lineas[:16])
        return (f'<pre class="code">{html.escape(cuerpo)}\n...</pre>'
                f'<p class="res">Resultado: grafo nuevo de <b>{len(r.graph)} triples</b> (se muestra el inicio).</p>')
    cab = [str(v) for v in r.vars]
    filas = list(r)
    def celda(x):
        if x is None:
            return "–"
        return G.namespace_manager.normalizeUri(x) if isinstance(x, URIRef) else str(x)
    t = "<table class='res'><tr>" + "".join(f"<th>{html.escape(c)}</th>" for c in cab) + "</tr>"
    for fila in filas[:max_filas]:
        t += "<tr>" + "".join(f"<td>{html.escape(celda(x))}</td>" for x in fila) + "</tr>"
    t += "</table>"
    extra = f" (se muestran {max_filas})" if len(filas) > max_filas else ""
    return t + f'<p class="res">Resultado: <b>{len(filas)} filas</b>{extra}.</p>'


def construir(repo):
    t = (AQUI / "plantilla.html").read_text(encoding="utf-8")
    t = re.sub(r"\{\{RQ:(\d\d)\}\}", lambda m: codigo(m.group(1)), t)
    t = re.sub(r"\{\{RES:(\d\d)\}\}", lambda m: resultado(m.group(1)), t)
    t = t.replace("{{REPO}}", repo)
    tmp = AQUI / "_build.html"
    tmp.write_text(t, encoding="utf-8")
    salida = RAIZ / "docs" / "Informe_Final_GameGraph.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    "--allow-file-access-from-files", f"--print-to-pdf={salida}", tmp.as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    tmp.unlink()
    print(salida)
    # Rúbrica de autoevaluación
    r = (AQUI / "rubrica.html").read_text(encoding="utf-8").replace("{{REPO}}", repo)
    tmp.write_text(r, encoding="utf-8")
    salida_r = RAIZ / "docs" / "Rubrica_Autoevaluacion.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={salida_r}", tmp.as_uri()],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
    tmp.unlink()
    print(salida_r)


if __name__ == "__main__":
    construir(sys.argv[1] if len(sys.argv) > 1 else "https://github.com/n4t-h4n/gamegraph-proyecto-final")
