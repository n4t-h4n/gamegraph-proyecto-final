"""
GameGraph - Aplicación web (Streamlit)
Proyecto final de Web Semántica y Ontologías - Marcelo Vieri Silva Cabrera

Ejecutar:  streamlit run app.py
"""
import re
import sys
from pathlib import Path

import pandas as pd
import streamlit as st
from rdflib import URIRef
from rdflib.namespace import OWL, RDF

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from gamegraph import grafo, wikidata as wd  # noqa: E402
from gamegraph.config import GG, WD, CONSULTAS, PREFIJOS  # noqa: E402

st.set_page_config(page_title="GameGraph", page_icon="🎮", layout="wide")

PAGINAS = {
    "inicio": "🏠 Inicio",
    "buscar": "🔎 Buscar juegos",
    "ficha": "🎮 Ficha del juego (integración)",
    "sparql": "🧩 Consultas SPARQL",
    "importar": "⬇️ Importar desde Wikidata",
    "enlaces": "🔗 Alineación y enlaces",
}


# --------------------------------------------------------------------------- datos
@st.cache_resource
def grafo_base():
    return grafo.cargar()


@st.cache_resource
def grafo_razonado():
    return grafo.razonar(grafo_base())


def recargar():
    grafo_base.clear()
    grafo_razonado.clear()


@st.cache_data(ttl=3600, show_spinner="Consultando el endpoint SPARQL de Wikidata...")
def wd_detalle(q):
    return wd.detalle_juego(q)


@st.cache_data(ttl=3600, show_spinner="Consultando el endpoint SPARQL de Wikidata...")
def wd_otros(q_dev, excluir):
    return wd.otros_juegos_de(q_dev, excluir)


@st.cache_data(ttl=3600, show_spinner="Consultando Wikidata...")
def wd_sparql(consulta):
    return wd.sparql(consulta)


def corto(g, t):
    if isinstance(t, URIRef):
        return g.namespace_manager.normalizeUri(t)
    return None if t is None else t.toPython() if hasattr(t, "toPython") else str(t)


def a_tabla(g, resultado):
    filas = [[corto(g, v) for v in fila] for fila in resultado]
    cols = [str(v) for v in resultado.vars]
    return pd.DataFrame(filas, columns=cols)


def sel(g, consulta, **bind):
    return a_tabla(g, grafo.consultar(g, consulta, {k: v for k, v in bind.items()}))


def juegos(g):
    df = sel(g, "SELECT ?juego ?titulo WHERE { ?juego a gg:Videojuego ; gg:titulo ?titulo } ORDER BY ?titulo")
    return {r.titulo: GG[r.juego.split(":", 1)[1]] for r in df.itertuples()}


def leer_rq(ruta):
    texto = ruta.read_text(encoding="utf-8")
    meta = dict(re.findall(r"^# (\w+): (.*)$", texto, re.M))
    return meta, texto


def ir_a(pagina, **params):
    st.query_params.clear()
    st.query_params["pagina"] = pagina
    for k, v in params.items():
        st.query_params[k] = v
    st.rerun()


# --------------------------------------------------------------------------- navegación
pagina_qp = st.query_params.get("pagina", "inicio")
claves = list(PAGINAS)
with st.sidebar:
    st.title("🎮 GameGraph")
    st.caption("Explorador semántico de videojuegos\n\nRDF · OWL · SPARQL · Wikidata")
    elegida = st.radio("Sección", claves, index=claves.index(pagina_qp) if pagina_qp in claves else 0,
                       format_func=PAGINAS.get, label_visibility="collapsed")
    if elegida != pagina_qp:
        ir_a(elegida)
    st.divider()
    g0 = grafo_base()
    st.caption(f"Grafo cargado: **{len(g0)}** triples")
    st.caption("Autor: Marcelo Vieri Silva Cabrera")

G = grafo_base()
pagina = elegida


# =========================================================================== INICIO
if pagina == "inicio":
    st.title("GameGraph: explorador semántico de videojuegos")
    st.write(
        "La información sobre videojuegos está repartida entre tiendas, wikis y sitios de reseñas, "
        "cada uno con su propio formato. **GameGraph** la representa con una **ontología OWL** y datos "
        "**RDF**, la consulta con **SPARQL** y la completa con datos de **Wikidata**, enlazando los "
        "recursos con `owl:sameAs`. Así se pueden hacer preguntas que cruzan varias fuentes: buscar "
        "por género incluidos los subgéneros, recomendar juegos parecidos o ver en una sola ficha lo que "
        "dicen los datos propios y la fuente externa.")
    c = st.columns(5)
    n = lambda q: int(sel(G, q).iloc[0, 0])  # noqa: E731
    c[0].metric("Triples", len(G))
    c[1].metric("Videojuegos", n("SELECT (COUNT(?j) AS ?n) WHERE { ?j a gg:Videojuego }"))
    c[2].metric("Desarrolladoras", n("SELECT (COUNT(?d) AS ?n) WHERE { ?d a gg:Desarrolladora }"))
    c[3].metric("Reseñas", n("SELECT (COUNT(?r) AS ?n) WHERE { ?r a gg:Resena }"))
    c[4].metric("Enlaces owl:sameAs", n("SELECT (COUNT(*) AS ?n) WHERE { ?a owl:sameAs ?b FILTER(STRSTARTS(STR(?b), STR(wd:))) }"))

    st.subheader("Arquitectura")
    st.graphviz_chart("""
    digraph {
      rankdir=LR; node [shape=box, style="rounded", fontname="Arial"];
      user [label="Usuario\\n(navegador)"];
      app  [label="Aplicación Streamlit\\napp.py"];
      lib  [label="Módulo gamegraph\\n(RDFLib + owlrl + requests)"];
      ttl  [label="Archivos RDF/Turtle\\nontología + datos\\nalineación + enlaces", shape=folder];
      owl  [label="gamegraph.owl\\n(Protégé)", shape=folder];
      wds  [label="Wikidata\\nendpoint SPARQL", shape=cylinder];
      api  [label="Wikidata\\nAPI REST", shape=cylinder];
      user -> app -> lib;
      lib -> ttl [label="carga y consulta\\nSPARQL"];
      owl -> ttl [style=dashed, label="misma ontología"];
      lib -> wds [label="consultas SPARQL\\nen vivo"];
      lib -> api [label="búsqueda de candidatos\\n(generación de enlaces)"];
    }""")
    st.subheader("¿Qué se puede hacer?")
    st.markdown("""
- **Buscar juegos** por género (incluye subgéneros), plataforma, desarrolladora y año. Cada búsqueda es una consulta SPARQL.
- **Ficha del juego**: junta los datos propios con los de Wikidata (imagen, distribuidora, premios, plataformas) y muestra en qué coinciden y en qué difieren las dos fuentes. Incluye recomendaciones.
- **Consultas SPARQL**: las 8 consultas del proyecto (SELECT, FILTER, OPTIONAL, GROUP BY, ASK, CONSTRUCT) y un editor libre.
- **Importar desde Wikidata**: descubre juegos nuevos de una desarrolladora en Wikidata y los agrega al grafo con la ontología GameGraph.
- **Alineación y enlaces**: correspondencias con schema.org y Wikidata, y razonamiento OWL-RL.
""")


# =========================================================================== BUSCAR
elif pagina == "buscar":
    st.title("🔎 Buscar juegos")
    generos = sel(G, "SELECT ?g ?n WHERE { ?g a gg:Genero ; gg:nombre ?n } ORDER BY ?n")
    plats = sel(G, "SELECT ?p ?n WHERE { ?p a/rdfs:subClassOf* gg:Plataforma ; gg:nombre ?n } ORDER BY ?n")
    devs = sel(G, "SELECT ?d ?n WHERE { ?d a gg:Desarrolladora ; gg:nombre ?n } ORDER BY ?n")
    c = st.columns([2, 2, 2, 3])
    f_gen = c[0].selectbox("Género (incluye subgéneros)", ["Todos"] + list(generos.n))
    f_pla = c[1].selectbox("Plataforma", ["Todas"] + list(plats.n))
    f_dev = c[2].selectbox("Desarrolladora", ["Todas"] + list(devs.n))
    f_anio = c[3].slider("Año de lanzamiento", 2005, 2026, (2005, 2026))
    f_txt = st.text_input("Título contiene", "")

    filtros = []
    if f_gen != "Todos":
        filtros.append(f"  ?juego gg:tieneGenero/gg:esSubgeneroDe* {generos[generos.n == f_gen].g.iloc[0]} .")
    if f_pla != "Todas":
        filtros.append(f"  ?juego gg:disponibleEn {plats[plats.n == f_pla].p.iloc[0]} .")
    if f_dev != "Todas":
        filtros.append(f"  ?juego gg:desarrolladoPor {devs[devs.n == f_dev].d.iloc[0]} .")
    texto = f_txt.replace('"', "").strip()
    consulta = f"""SELECT ?titulo ?desarrolladora ?anio
       (GROUP_CONCAT(DISTINCT ?gen; separator=", ") AS ?generos)
       (GROUP_CONCAT(DISTINCT ?pla; separator=", ") AS ?plataformas)
WHERE {{
  ?juego a gg:Videojuego ; gg:titulo ?titulo ; gg:fechaLanzamiento ?f ;
         gg:desarrolladoPor/gg:nombre ?desarrolladora ;
         gg:tieneGenero/gg:nombre ?gen ; gg:disponibleEn/gg:nombre ?pla .
{chr(10).join(filtros)}
  BIND (YEAR(?f) AS ?anio)
  FILTER (?anio >= {f_anio[0]} && ?anio <= {f_anio[1]})
  {f'FILTER (CONTAINS(LCASE(?titulo), LCASE("{texto}")))' if texto else ""}
}}
GROUP BY ?titulo ?desarrolladora ?anio
ORDER BY DESC(?anio)"""
    df = sel(G, consulta)
    st.write(f"**{len(df)}** juegos encontrados")
    st.dataframe(df, hide_index=True, width="stretch")
    with st.expander("Ver la consulta SPARQL generada"):
        st.code(consulta, language="sparql")
    if len(df):
        c1, c2 = st.columns([3, 1])
        elegido = c1.selectbox("Abrir ficha de", list(df.titulo), label_visibility="collapsed")
        if c2.button("Abrir ficha →", width="stretch"):
            ir_a("ficha", juego=str(juegos(G)[elegido]).split("#")[1])


# =========================================================================== FICHA
elif pagina == "ficha":
    st.title("🎮 Ficha del juego")
    mapa = juegos(G)
    titulos = list(mapa)
    qp = st.query_params.get("juego")
    pre = next((t for t, u in mapa.items() if str(u).endswith("#" + str(qp))), "Elden Ring")
    titulo = st.selectbox("Videojuego", titulos, index=titulos.index(pre) if pre in titulos else 0)
    juego = mapa[titulo]
    q = grafo.qid_de(G, juego)

    izq, der = st.columns(2)
    with izq:
        st.subheader("📘 Datos propios (GameGraph · SPARQL local)")
        info = sel(G, """SELECT ?fecha ?esrb ?dev ?pais ?saga WHERE {
              ?j gg:fechaLanzamiento ?fecha ; gg:desarrolladoPor ?d . ?d gg:nombre ?dev .
              OPTIONAL { ?d gg:pais ?pais } OPTIONAL { ?j gg:clasificacionEdad ?esrb }
              OPTIONAL { ?j gg:perteneceASaga/gg:nombre ?saga } }""", j=juego)
        lista = lambda prop: sorted(sel(G, f"SELECT ?n WHERE {{ ?j {prop}/gg:nombre ?n }}", j=juego).n)  # noqa: E731
        if len(info):
            r = info.iloc[0]
            st.markdown(f"""
| Campo | Valor |
|---|---|
| Título | **{titulo}** |
| Lanzamiento | {r.fecha} |
| Desarrolladora | {r.dev} ({r.pais or '-'}) |
| Saga | {r.saga or '-'} |
| Clasificación ESRB | {r.esrb or '-'} |
| Géneros | {', '.join(lista('gg:tieneGenero'))} |
| Plataformas | {', '.join(lista('gg:disponibleEn'))} |
| Premios | {', '.join(f"{c} {a}" for c, a in sel(G, 'SELECT ?c ?a WHERE { ?j gg:ganoPremio ?p . ?p gg:categoria ?c ; gg:anio ?a }', j=juego).itertuples(index=False)) or '-'} |
| Enlace owl:sameAs | {f'[wd:{q}](https://www.wikidata.org/wiki/{q})' if q else 'sin enlace'} |
""")
        res = sel(G, """SELECT ?usuario ?puntuacion ?comentario WHERE {
              ?r gg:evalua ?j ; gg:puntuacion ?puntuacion ; gg:comentario ?comentario .
              ?u gg:escribe ?r ; gg:nombreUsuario ?usuario }""", j=juego)
        st.markdown("**Reseñas de jugadores**")
        if len(res):
            st.dataframe(res, hide_index=True, width="stretch")
        else:
            st.caption("Sin reseñas.")

    with der:
        st.subheader("🌐 Datos externos (Wikidata · SPARQL en vivo)")
        ext = {}
        if not q:
            st.warning("Este juego no tiene enlace owl:sameAs con Wikidata, así que no se puede "
                       "completar con información externa (ver la consulta 08 y el informe).")
        else:
            try:
                ext = wd_detalle(q)
            except Exception as e:  # sin internet o Wikidata caído
                st.error(f"No se pudo consultar Wikidata: {e}")
            if ext:
                if ext.get("imagen"):
                    st.image(ext["imagen"][0]["uri"] + "?width=420", width=300)
                etiquetas = lambda k: ", ".join(sorted(x["label"] for x in ext.get(k, []))) or "-"  # noqa: E731
                st.markdown(f"""
| Dato de Wikidata | Valor |
|---|---|
| Distribuidora (P123) | {etiquetas('distribuidora')} |
| Premios recibidos (P166) | {len(ext.get('premio', []))} premios |
| Modos de juego (P404) | {etiquetas('modo')} |
| Sitio web oficial (P856) | {ext['web'][0]['uri'] if ext.get('web') else '-'} |
| Wikipedia en español | {f"[abrir artículo]({ext['wikipedia'][0]['uri']})" if ext.get('wikipedia') else '-'} |
""")
                with st.expander(f"Ver los {len(ext.get('premio', []))} premios según Wikidata"):
                    st.write(sorted({x['label'] for x in ext.get('premio', [])}))

    if q and ext:
        st.subheader("🔗 Integración: ¿qué dice cada fuente?")
        st.caption("Los valores de Wikidata se traducen a recursos de GameGraph con los enlaces owl:sameAs "
                   "de plataformas y géneros. Así se ve en qué coinciden las fuentes y qué aporta cada una.")
        filas = []
        for clave, prop, nombre in (("plataforma", "gg:disponibleEn", "Plataforma"), ("genero", "gg:tieneGenero", "Género")):
            propios = {u: n for u, n in sel(G, f"SELECT ?u ?n WHERE {{ ?j {prop} ?u . ?u gg:nombre ?n }}", j=juego).itertuples(index=False)}
            vistos = set()
            for x in ext.get(clave, []):
                r = grafo.recurso_de(G, wd.qid(x["uri"]))
                ru = corto(G, r) if r is not None else None
                if ru in propios:
                    filas.append([nombre, propios[ru], x["label"], "✅ En ambas fuentes"])
                    vistos.add(ru)
                else:
                    filas.append([nombre, "-", x["label"], "🌐 Solo en Wikidata" + ("" if r is not None else " (sin enlace)")])
            for u, n in propios.items():
                if u not in vistos:
                    filas.append([nombre, n, "-", "📘 Solo en GameGraph"])
        st.dataframe(pd.DataFrame(filas, columns=["Tipo", "GameGraph", "Wikidata", "Resultado"]),
                     hide_index=True, width="stretch")

    st.subheader("⭐ Recomendaciones (consulta SPARQL 04)")
    meta, texto = leer_rq(CONSULTAS / "04_recomendaciones.rq")
    rq = re.sub(r"VALUES \?base \{[^}]*\}", "VALUES ?base { " + corto(G, juego) + " }", texto)
    st.dataframe(a_tabla(G, G.query(rq)), hide_index=True, width="stretch")

    with st.expander("Ver el subgrafo RDF de este juego"):
        lineas = []
        nodo = lambda u: corto(G, u).replace('"', "'")  # noqa: E731
        for p, o in G.predicate_objects(juego):
            if p == RDF.type and o == OWL.NamedIndividual:
                continue
            etiqueta = corto(G, p)
            destino = nodo(o) if isinstance(o, URIRef) else str(o)[:40].replace('"', "'")
            forma = "box" if isinstance(o, URIRef) else "note"
            lineas.append(f'"{destino}" [shape={forma}]; "{nodo(juego)}" -> "{destino}" [label="{etiqueta}"];')
        st.graphviz_chart('digraph { rankdir=LR; node [fontname="Arial", fontsize=10]; edge [fontsize=9]; '
                          + " ".join(lineas) + " }")


# =========================================================================== SPARQL
elif pagina == "sparql":
    st.title("🧩 Consultas SPARQL")
    archivos = sorted(CONSULTAS.glob("*.rq"))
    nombres = [f"{a.stem[:2]} · {leer_rq(a)[0].get('Titulo', a.stem)}" for a in archivos]
    idx = st.selectbox("Consulta del proyecto (carpeta consultas/)", range(len(archivos)),
                       format_func=lambda i: nombres[i],
                       index=min(int(st.query_params.get("q", 1)) - 1, len(archivos) - 1))
    meta, texto = leer_rq(archivos[idx])
    st.markdown(f"**Propósito:** {meta.get('Proposito', '')}  \n**Técnicas:** `{meta.get('Tecnicas', '')}`")
    razonar = st.checkbox("Ejecutar sobre el grafo con razonamiento OWL-RL", value=False)
    consulta = st.text_area("Código SPARQL (puedes editarlo)", texto, height=330)
    if st.button("▶ Ejecutar consulta", type="primary") or st.query_params.get("ejecutar"):
        g = grafo_razonado() if razonar else G
        try:
            r = g.query(consulta)
            if r.type == "ASK":
                st.success(f"Resultado ASK: **{'Verdadero' if r.askAnswer else 'Falso'}**")
            elif r.type == "CONSTRUCT":
                st.success(f"CONSTRUCT generó un grafo nuevo de {len(r.graph)} triples")
                r.graph.bind("schema", "https://schema.org/")
                st.code(r.graph.serialize(format="turtle")[:6000], language="turtle")
            else:
                df = a_tabla(g, r)
                st.success(f"{len(df)} resultados")
                st.dataframe(df, hide_index=True, width="stretch")
        except Exception as e:
            st.error(f"Error en la consulta: {e}")

    st.divider()
    st.subheader("Consultas al endpoint externo de Wikidata")
    ext = sorted((CONSULTAS / "externas").glob("*.rq"))
    j = st.selectbox("Consulta externa", range(len(ext)), format_func=lambda i: leer_rq(ext[i])[0].get("Titulo"))
    m2, t2 = leer_rq(ext[j])
    st.caption(m2.get("Proposito", ""))
    c2 = st.text_area("SPARQL para https://query.wikidata.org/sparql", t2, height=260)
    if st.button("▶ Ejecutar en Wikidata"):
        try:
            st.dataframe(pd.DataFrame(wd_sparql(c2)), hide_index=True, width="stretch")
        except Exception as e:
            st.error(f"No se pudo consultar Wikidata: {e}")


# =========================================================================== IMPORTAR
elif pagina == "importar":
    st.title("⬇️ Importar videojuegos desde Wikidata")
    st.write("1) Elige una desarrolladora que ya está enlazada con Wikidata. 2) La app consulta el endpoint "
             "SPARQL de Wikidata y muestra sus juegos que **todavía no están** en GameGraph. 3) Al importar uno, "
             "sus datos se convierten a la ontología GameGraph: desarrolladora, plataformas y géneros se "
             "conectan con los recursos propios mediante los enlaces `owl:sameAs`.")
    devs = sel(G, """SELECT ?d ?n ?w WHERE { ?d a gg:Desarrolladora ; gg:nombre ?n ; owl:sameAs ?w .
                     FILTER(STRSTARTS(STR(?w), STR(wd:))) } ORDER BY ?n""")
    dev = st.selectbox("Desarrolladora", list(devs.n))
    q_dev = devs[devs.n == dev].w.iloc[0].split(":")[1]
    ya = tuple(sorted(wd.qid(o) for s, o in G.subject_objects(OWL.sameAs) if str(o).startswith(str(WD))))
    try:
        otros = wd_otros(q_dev, ya)
    except Exception as e:
        st.error(f"No se pudo consultar Wikidata: {e}")
        otros = []
    st.write(f"Wikidata registra **{len(otros)}** juegos de {dev} que no están en GameGraph:")
    tabla = pd.DataFrame([{"QID": wd.qid(o["juego"]), "Título": o.get("juegoLabel"),
                           "Lanzamiento": o.get("lanzamiento", "")[:10]} for o in otros])
    st.dataframe(tabla, hide_index=True, width="stretch", height=240)
    if len(tabla):
        opcion = st.selectbox("Juego a importar", range(len(tabla)),
                              format_func=lambda i: f"{tabla.iloc[i]['Título']} ({tabla.iloc[i]['QID']})")
        q_sel = tabla.iloc[opcion]["QID"]
        if st.button("👁 Vista previa de los triples"):
            st.session_state["previa"] = grafo.preparar_importacion(G, q_sel)
        if "previa" in st.session_state:
            uri, titulo, nuevo, sin = st.session_state["previa"]
            st.code(nuevo.serialize(format="turtle"), language="turtle")
            if sin:
                st.caption(f"{len(sin)} valores de Wikidata no se importaron porque no tienen enlace "
                           f"owl:sameAs en GameGraph: " + ", ".join(f"{p}={v}" for p, v in sin[:12]))
            if st.button(f"✅ Importar «{titulo}» a GameGraph", type="primary"):
                grafo.guardar_importacion(nuevo)
                del st.session_state["previa"]
                recargar()
                st.success(f"«{titulo}» se guardó en datos/importados.ttl. Ya aparece en el buscador, "
                           "en las consultas SPARQL y en las fichas.")
    imp = sel(G, """SELECT ?titulo ?fuente WHERE {
        ?j a gg:Videojuego ; gg:titulo ?titulo ; <http://purl.org/dc/terms/source> ?fuente }""")
    st.subheader("Juegos importados hasta ahora")
    if len(imp):
        st.dataframe(imp, hide_index=True, width="stretch")
    else:
        st.caption("Todavía ninguno.")


# =========================================================================== ENLACES
elif pagina == "enlaces":
    st.title("🔗 Alineación de esquemas y enlaces RDF")
    st.subheader("Correspondencias con schema.org y Wikidata")
    al = sel(G, """SELECT ?termino ?relacion ?externo WHERE {
        VALUES ?relacion { owl:equivalentClass owl:equivalentProperty rdfs:subClassOf rdfs:subPropertyOf }
        ?termino ?relacion ?externo .
        FILTER(STRSTARTS(STR(?termino), STR(gg:)) && !STRSTARTS(STR(?externo), STR(gg:)) && isIRI(?externo)) }
        ORDER BY ?relacion ?termino""")
    st.dataframe(al, hide_index=True, width="stretch")
    st.caption("Equivalencia (owl:equivalent*) solo cuando el significado es exactamente el mismo; "
               "rdfs:subClassOf / subPropertyOf cuando el término externo es más general.")

    st.subheader("Enlaces owl:sameAs generados con Wikidata")
    en = sel(G, """SELECT ?tipo ?recurso ?wikidata WHERE { ?recurso owl:sameAs ?wikidata ; a ?c .
        ?c rdfs:subClassOf* ?tipoC . VALUES ?tipoC { gg:Videojuego gg:Desarrolladora gg:Plataforma gg:Genero }
        FILTER(STRSTARTS(STR(?wikidata), STR(wd:))) BIND(STRAFTER(STR(?tipoC), "#") AS ?tipo) }
        ORDER BY ?tipo ?recurso""").drop_duplicates()
    en["enlace"] = "https://www.wikidata.org/wiki/" + en.wikidata.str.split(":").str[1]
    st.dataframe(en, hide_index=True, width="stretch",
                 column_config={"enlace": st.column_config.LinkColumn("Abrir en Wikidata")})

    st.subheader("Prueba de razonamiento (OWL-RL)")
    st.caption("Con el razonador, las equivalencias y los enlaces permiten consultar los datos propios usando el "
               "vocabulario de schema.org o de Wikidata.")
    R = grafo_razonado()
    c1, c2 = st.columns(2)
    q1 = "SELECT (COUNT(DISTINCT ?j) AS ?n) WHERE { ?j a schema:VideoGame FILTER(STRSTARTS(STR(?j), STR(gg:))) }"
    c1.metric("Juegos que son schema:VideoGame (sin razonar)", int(sel(G, q1).iloc[0, 0]))
    c2.metric("Juegos que son schema:VideoGame (con razonador)", int(sel(R, q1).iloc[0, 0]))
    st.markdown("**Consulta escrita solo con Wikidata:** juegos cuyo `wdt:P178` (desarrollador) es "
                "`wd:Q2414469` (FromSoftware), usando los datos de GameGraph:")
    q2 = """SELECT DISTINCT ?titulo WHERE { ?j wdt:P178 wd:Q2414469 ; gg:titulo ?titulo .
            FILTER(STRSTARTS(STR(?j), STR(gg:))) } ORDER BY ?titulo"""
    st.code(q2, language="sparql")
    st.dataframe(sel(R, q2), hide_index=True, width="stretch")
