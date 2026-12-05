"""
Pruebas automáticas del proyecto GameGraph.
Uso:  python src/pruebas.py          (las pruebas de Wikidata necesitan internet)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from rdflib import Graph  # noqa: E402
from rdflib.namespace import OWL, RDF  # noqa: E402

from gamegraph import grafo, wikidata as wd  # noqa: E402
from gamegraph.config import GG, SCHEMA, DATOS, ONTOLOGIA_OWL, CONSULTAS  # noqa: E402

resultados = []


def prueba(nombre):
    def deco(f):
        try:
            detalle = f()
            resultados.append(("OK", nombre, detalle))
        except Exception as e:  # noqa: BLE001
            resultados.append(("FALLA", nombre, f"{type(e).__name__}: {e}"))
        return f
    return deco


g = grafo.cargar(con_alineacion=False)
G = grafo.cargar()


def filas(nombre):
    return list(G.query((CONSULTAS / nombre).read_text(encoding="utf-8")))


@prueba("El Turtle carga y tiene clases, propiedades e individuos")
def _():
    c = len(set(g.subjects(RDF.type, OWL.Class)))
    o = len(set(g.subjects(RDF.type, OWL.ObjectProperty)))
    d = len(set(g.subjects(RDF.type, OWL.DatatypeProperty)))
    i = len(set(g.subjects(RDF.type, OWL.NamedIndividual)))
    assert c >= 5 and o >= 1 and d >= 1 and i >= 5
    return f"{len(g)} triples, {c} clases, {o} prop. objeto, {d} prop. datos, {i} individuos"


@prueba("El .owl de Protégé contiene los mismos datos que el .ttl")
def _():
    owl = Graph().parse(ONTOLOGIA_OWL, format="xml")
    ttl = Graph().parse(DATOS, format="turtle")
    individuos = set(ttl.subjects(RDF.type, OWL.NamedIndividual))
    assert individuos <= set(owl.subjects(RDF.type, OWL.NamedIndividual))
    return f"{len(owl)} triples en el .owl; {len(individuos)} individuos presentes en ambos"


@prueba("Todo videojuego tiene título, fecha, desarrolladora y plataforma")
def _():
    q = """SELECT ?j WHERE { ?j a gg:Videojuego .
           FILTER NOT EXISTS { ?j gg:titulo ?t ; gg:fechaLanzamiento ?f ; gg:desarrolladoPor ?d ; gg:disponibleEn ?p } }"""
    malos = list(grafo.consultar(g, q))
    assert not malos, malos
    return f"{len(set(g.subjects(RDF.type, GG.Videojuego)))} videojuegos completos"


@prueba("Toda reseña evalúa exactamente un videojuego y tiene puntuación 1-5")
def _():
    q = """SELECT ?r (COUNT(?j) AS ?n) WHERE { ?r a gg:Resena ; gg:evalua ?j ; gg:puntuacion ?p .
           FILTER(?p >= 1 && ?p <= 5) } GROUP BY ?r"""
    res = list(grafo.consultar(g, q))
    assert res and all(int(n) == 1 for _, n in res)
    return f"{len(res)} reseñas válidas"


@prueba("Consulta 01: catálogo en PC desde 2017")
def _():
    f = filas("01_catalogo_filtrado.rq")
    assert len(f) >= 5 and all(str(x.fecha) >= "2017" for x in f)
    return f"{len(f)} juegos"


@prueba("Consulta 02: la jerarquía de géneros encuentra subgéneros")
def _():
    t = {str(x.titulo) for x in filas("02_juegos_por_genero_jerarquia.rq")}
    assert "Hollow Knight" in t  # Metroidvania -> Acción-aventura -> Acción
    return f"{len(t)} juegos de acción (incluye Hollow Knight vía Metroidvania)"


@prueba("Consulta 03: ranking con OPTIONAL incluye juegos sin reseñas")
def _():
    f = filas("03_ranking_resenas.rq")
    assert len(f) == len(set(g.subjects(RDF.type, GG.Videojuego)))
    return f"{len(f)} juegos; primero: {f[0].titulo} ({f[0].promedio})"


@prueba("Consulta 04: recomendaciones para Elden Ring")
def _():
    f = filas("04_recomendaciones.rq")
    assert f and "Elden Ring" not in {str(x.titulo) for x in f}
    return ", ".join(f"{x.titulo} ({x.puntaje})" for x in f[:3])


@prueba("Consulta 05: resumen por desarrolladora")
def _():
    f = filas("05_resumen_desarrolladoras.rq")
    assert str(f[0].desarrolladora) == "FromSoftware"
    return f"{len(f)} desarrolladoras; FromSoftware: {f[0].juegos} juegos, {f[0].premios} premios"


@prueba("Consulta 06: ASK devuelve verdadero")
def _():
    r = G.query((CONSULTAS / "06_ask_premio_pc.rq").read_text(encoding="utf-8"))
    assert r.askAnswer is True
    return "True"


@prueba("Consulta 07: CONSTRUCT genera un grafo schema.org")
def _():
    r = G.query((CONSULTAS / "07_construct_schema_org.rq").read_text(encoding="utf-8"))
    assert len(r.graph) > 50
    return f"{len(r.graph)} triples nuevos"


@prueba("Consulta 08: detecta los recursos sin enlace")
def _():
    t = {str(x.nombre) for x in filas("08_recursos_sin_enlace.rq")}
    assert "Super Mario Odyssey" in t
    return ", ".join(sorted(t))


@prueba("Razonador OWL-RL: equivalencias y enlaces")
def _():
    R = grafo.razonar(G)
    n = len({s for s in R.subjects(RDF.type, SCHEMA.VideoGame) if str(s).startswith(str(GG))})
    juegos = len(set(G.subjects(RDF.type, GG.Videojuego)))
    assert n == juegos
    return f"{len(G)} -> {len(R)} triples; {n}/{juegos} juegos son schema:VideoGame"


@prueba("Wikidata (SPARQL): detalle de Elden Ring")
def _():
    d = wd.detalle_juego("Q64826862")
    dist = {x["label"] for x in d.get("distribuidora", [])}
    assert any("Bandai" in x for x in dist)
    return f"distribuidoras: {', '.join(sorted(dist))}; {len(d.get('premio', []))} premios"


@prueba("Wikidata (SPARQL): otros juegos de FromSoftware no incluidos")
def _():
    ya = [wd.qid(o) for _, o in G.subject_objects(OWL.sameAs) if str(o).startswith(str(grafo.WD))]
    otros = wd.otros_juegos_de("Q2414469", ya)
    assert otros
    return f"{len(otros)} juegos nuevos disponibles para importar"


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for estado, nombre, detalle in resultados:
        print(f"[{estado:^5}] {nombre}\n         {detalle}")
    ok = sum(1 for r in resultados if r[0] == "OK")
    print(f"\n{ok}/{len(resultados)} pruebas correctas")
    sys.exit(0 if ok == len(resultados) else 1)
