"""
Generación de enlaces RDF (owl:sameAs) entre GameGraph y Wikidata.

Reglas (ninguna se basa solo en que los nombres se parezcan):

  VIDEOJUEGOS  gg:Juego owl:sameAs wd:Q  si el candidato de Wikidata
     1. es instancia de "videojuego" (wdt:P31 wd:Q7889),
     2. tiene el mismo título (etiqueta o alias en es/en/multilingüe),
     3. su desarrollador (wdt:P178) tiene el mismo nombre que la desarrolladora de GameGraph,
     4. su año de publicación (wdt:P577) coincide,
     y es el ÚNICO candidato que cumple las 4 condiciones.

  DESARROLLADORAS  se enlazan con la entidad que Wikidata registra como desarrollador
     (P178) de un juego ya enlazado, si los nombres coinciden.

  PLATAFORMAS Y GÉNEROS  se enlazan con una entidad que Wikidata usa como plataforma
     (P400) o género (P136) de un juego ya enlazado, si su nombre coincide con el de
     GameGraph y hay UNA sola entidad así. Es decir, ambas fuentes afirman que ese
     mismo juego tiene esa plataforma o ese género.
"""
from rdflib import Graph, Literal
from rdflib.namespace import OWL, RDF, RDFS

from . import wikidata as wd
from .config import GG, WD, DATOS, ENLACES, PREFIJOS

# Nombres equivalentes (traducciones o nombres comerciales) para comparar con Wikidata.
ALIAS = {
    "Nintendo Entertainment Planning & Development": {"nintendo epd"},
    "PC (Windows)": {"microsoft windows", "windows"},
    "Xbox Series X/S": {"xbox series x and series s", "xbox series x|s", "xbox series x/s"},
    "Rol": {"role-playing video game", "videojuego de rol"},
    "Rol de acción": {"action role-playing game", "videojuego de rol de acción"},
    "Acción": {"action game", "videojuego de acción"},
    "Acción-aventura": {"action-adventure game", "videojuego de acción-aventura", "videojuego de acción y aventura"},
    "Metroidvania": {"metroidvania"},
    "Mundo abierto": {"open world", "mundo abierto", "videojuego de mundo abierto"},
    "Rol por turnos": {"turn-based role-playing video game", "turn-based role-playing game",
                       "videojuego de rol por turnos"},
    "Plataformas": {"platform game", "videojuego de plataformas"},
    "Roguelike": {"roguelike", "roguelike video game"},
}


def esperados(nombre):
    return {wd.normalizar(nombre)} | {wd.normalizar(a) for a in ALIAS.get(str(nombre), set())}


def enlazar_juegos(g, log=print):
    """Devuelve {uri_juego: (qid_juego, qid_desarrolladora, entidad_wikidata)}."""
    q = PREFIJOS + """
        SELECT ?juego ?titulo ?fecha ?dev ?nombreDev WHERE {
            ?juego a gg:Videojuego ; gg:titulo ?titulo ; gg:fechaLanzamiento ?fecha ;
                   gg:desarrolladoPor ?dev .
            ?dev gg:nombre ?nombreDev .
        } ORDER BY ?titulo"""
    res = {}
    for juego, titulo, fecha, dev, nombre_dev in g.query(q):
        anio = str(fecha)[:4]
        log(f"\n> {titulo} ({anio}) - {nombre_dev}")
        ids = [c["id"] for c in wd.buscar(str(titulo))]
        ents = wd.entidades(ids)
        devs = sorted({d for i in ids for d in wd.valores(ents[i], "P178")})
        nombres_dev = {k: wd.nombres(e) for k, e in wd.entidades(devs, "labels|aliases").items()} if devs else {}
        ok_dev = esperados(nombre_dev)
        coincidencias = []
        for i in ids:
            e = ents[i]
            c1 = "Q7889" in wd.valores(e, "P31")
            c2 = wd.normalizar(titulo) in wd.nombres(e)
            c3 = [d for d in wd.valores(e, "P178") if nombres_dev.get(d, set()) & ok_dev]
            c4 = anio in {t[1:5] for t in wd.valores(e, "P577")}
            ok = c1 and c2 and bool(c3) and c4
            log(f"   {i:<11} videojuego={c1!s:<5} titulo={c2!s:<5} desarrolladora={bool(c3)!s:<5} "
                f"anio={c4!s:<5} -> {'ACEPTADO' if ok else 'descartado'}")
            if ok:
                coincidencias.append((i, c3[0], e))
        if len(coincidencias) == 1:
            res[juego] = coincidencias[0]
        else:
            log(f"   Sin enlace: {len(coincidencias)} candidatos cumplen las 4 condiciones.")
    return res


def enlazar_por_valores(g, juegos, clase, prop_wd, log=print):
    """Enlaza plataformas (P400) o géneros (P136) usando los valores que Wikidata
    asigna a los juegos ya enlazados."""
    candidatos = sorted({v for (_, _, e) in juegos.values() for v in wd.valores(e, prop_wd)})
    nombres_c = {k: wd.nombres(e) for k, e in wd.entidades(candidatos, "labels|aliases").items()}
    res = {}
    q = PREFIJOS + f"SELECT ?r ?n WHERE {{ ?r a/rdfs:subClassOf* gg:{clase} ; gg:nombre ?n . }} ORDER BY ?n"
    for recurso, nombre in g.query(q):
        coinciden = [k for k, ns in nombres_c.items() if ns & esperados(nombre)]
        estado = f"-> wd:{coinciden[0]}" if len(coinciden) == 1 else f"sin enlace ({len(coinciden)} coincidencias)"
        log(f"   {str(nombre):<20} {estado}")
        if len(coinciden) == 1:
            res[recurso] = coinciden[0]
    return res


def generar(log=print):
    g = Graph()
    g.parse(DATOS, format="turtle")

    log("=" * 70 + "\n VIDEOJUEGOS\n" + "=" * 70)
    juegos = enlazar_juegos(g, log)

    enlaces = Graph()
    for p, ns in (("gg", GG), ("wd", WD), ("owl", OWL), ("rdfs", RDFS)):
        enlaces.bind(p, ns)
    for juego, (qj, qd, _) in juegos.items():
        enlaces.add((juego, OWL.sameAs, WD[qj]))
        enlaces.add((g.value(juego, GG.desarrolladoPor), OWL.sameAs, WD[qd]))

    for titulo, clase, prop in (("PLATAFORMAS", "Plataforma", "P400"), ("GÉNEROS", "Genero", "P136")):
        log("\n" + "=" * 70 + f"\n {titulo} (valores {prop} de los juegos enlazados)\n" + "=" * 70)
        for recurso, q in enlazar_por_valores(g, juegos, clase, prop, log).items():
            enlaces.add((recurso, OWL.sameAs, WD[q]))

    cabecera = ("# Enlaces owl:sameAs generados por src/generar_enlaces.py (no se escriben a mano).\n"
                "# Reglas: ver la documentación de src/gamegraph/enlaces.py\n\n")
    ENLACES.write_text(cabecera + enlaces.serialize(format="turtle"), encoding="utf-8")
    n = len(list(enlaces.triples((None, OWL.sameAs, None))))
    log(f"\n{len(juegos)} de {len(set(g.subjects(RDF.type, GG.Videojuego)))} videojuegos enlazados; "
        f"{n} enlaces owl:sameAs guardados en enlaces/{ENLACES.name}")
    return enlaces
