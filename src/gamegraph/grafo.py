"""
Carga del grafo RDF de GameGraph e importación de videojuegos desde Wikidata.

El grafo de trabajo es la unión de cuatro archivos Turtle:
  datos/gamegraph.ttl           ontología + datos propios
  datos/importados.ttl          juegos traídos desde Wikidata con la aplicación
  enlaces/alineacion_esquemas.ttl  correspondencias con schema.org y Wikidata
  enlaces/enlaces_wikidata.ttl     enlaces owl:sameAs generados
"""
import re
import unicodedata
from datetime import date

from rdflib import Graph, Literal, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD, DCTERMS

from . import wikidata as wd
from .config import (GG, WD, DATOS, IMPORTADOS, ALINEACION, ENLACES, PREFIJOS)


def nuevo_grafo():
    g = Graph()
    for p, ns in (("gg", GG), ("wd", WD), ("owl", OWL), ("xsd", XSD), ("dcterms", DCTERMS)):
        g.bind(p, ns)
    return g


def cargar(con_alineacion=True):
    g = nuevo_grafo()
    g.parse(DATOS, format="turtle")
    if IMPORTADOS.exists():
        g.parse(IMPORTADOS, format="turtle")
    if con_alineacion:
        g.parse(ALINEACION, format="turtle")
        g.parse(ENLACES, format="turtle")
    return g


def razonar(g):
    """Copia del grafo con las inferencias OWL-RL (equivalencias, sameAs, inversas...)."""
    import owlrl
    r = nuevo_grafo()
    for t in g:
        r.add(t)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(r)
    return r


def consultar(g, sparql, bindings=None):
    return g.query(PREFIJOS + sparql if "PREFIX" not in sparql else sparql, initBindings=bindings or {})


def qid_de(g, recurso):
    """QID de Wikidata enlazado a un recurso de GameGraph (o None)."""
    for o in g.objects(recurso, OWL.sameAs):
        if str(o).startswith(str(WD)):
            return wd.qid(o)
    return None


def recurso_de(g, q):
    """Recurso de GameGraph enlazado a un QID de Wikidata (o None)."""
    for s in g.subjects(OWL.sameAs, WD[q]):
        if str(s).startswith(str(GG)):
            return s
    return None


def _slug(texto):
    t = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return "".join(p[0].upper() + p[1:] for p in re.findall(r"[A-Za-z0-9]+", t)) or "Juego"


def preparar_importacion(g, q):
    """Construye (sin guardar) los triples de un videojuego de Wikidata expresados con la
    ontología GameGraph. Solo se usan plataformas, géneros y desarrolladoras que ya
    tienen un enlace owl:sameAs, así los datos nuevos quedan conectados con los propios."""
    e = wd.entidades([q])[q]
    titulo = (e.get("labels", {}).get("es") or e.get("labels", {}).get("mul")
              or e.get("labels", {}).get("en") or {}).get("value", q)
    fechas = sorted(t[1:11] for t in wd.valores(e, "P577") if re.match(r"\+\d{4}-\d\d-\d\d", t))
    uri = GG[_slug(titulo)]
    if (uri, None, None) in g:
        uri = GG[_slug(titulo) + "_" + q]

    nuevo = nuevo_grafo()
    nuevo.add((uri, RDF.type, OWL.NamedIndividual))
    nuevo.add((uri, RDF.type, GG.Videojuego))
    nuevo.add((uri, GG.titulo, Literal(titulo)))
    if fechas:
        f = fechas[0].replace("-00", "-01")
        nuevo.add((uri, GG.fechaLanzamiento, Literal(f, datatype=XSD.date)))
    nuevo.add((uri, OWL.sameAs, WD[q]))
    nuevo.add((uri, DCTERMS.source, URIRef("https://www.wikidata.org/wiki/" + q)))
    nuevo.add((uri, DCTERMS.created, Literal(date.today().isoformat(), datatype=XSD.date)))

    sin_enlace = []
    for prop_wd, prop_gg in (("P178", GG.desarrolladoPor), ("P400", GG.disponibleEn), ("P136", GG.tieneGenero)):
        for v in wd.valores(e, prop_wd):
            r = recurso_de(g, v)
            if r is not None:
                nuevo.add((uri, prop_gg, r))
            else:
                sin_enlace.append((prop_wd, v))
    return uri, titulo, nuevo, sin_enlace


def guardar_importacion(nuevo):
    total = nuevo_grafo()
    if IMPORTADOS.exists():
        total.parse(IMPORTADOS, format="turtle")
    for t in nuevo:
        total.add(t)
    cabecera = ("# Videojuegos importados desde Wikidata con la aplicación GameGraph.\n"
                "# Cada uno conserva su enlace owl:sameAs y su fuente (dcterms:source).\n\n")
    IMPORTADOS.write_text(cabecera + total.serialize(format="turtle"), encoding="utf-8")
