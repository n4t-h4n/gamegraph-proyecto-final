"""
Acceso a la fuente externa: Wikidata.

Se usan dos interfaces públicas de Wikidata (no requieren clave de acceso):
  * Endpoint SPARQL  https://query.wikidata.org/sparql   (Alternativa B del examen)
  * API REST         https://www.wikidata.org/w/api.php  (Alternativa A, usada para
    buscar candidatos al generar los enlaces owl:sameAs)
"""
import time
import requests

ENDPOINT = "https://query.wikidata.org/sparql"
API = "https://www.wikidata.org/w/api.php"
CABECERAS = {"User-Agent": "GameGraph-student-project/1.0 (educational; Python requests)"}


def _get(url, params, intentos=6):
    """GET con reintentos: Wikidata responde 429 cuando se hacen muchas peticiones seguidas."""
    for i in range(intentos):
        r = requests.get(url, params=params, headers=CABECERAS, timeout=60)
        if r.status_code == 429:
            espera = int(r.headers.get("Retry-After", 0) or 0) or 10 * (i + 1)
            print(f"   (Wikidata pide esperar {espera} s...)")
            time.sleep(espera)
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("Wikidata no respondió después de varios intentos")


# --------------------------------------------------------------------------- SPARQL
def sparql(consulta):
    """Ejecuta una consulta SELECT en el endpoint de Wikidata y devuelve una lista de dicts."""
    datos = _get(ENDPOINT, {"query": consulta, "format": "json"})
    filas = []
    for b in datos["results"]["bindings"]:
        filas.append({k: v["value"] for k, v in b.items()})
    return filas


def qid(uri):
    """http://www.wikidata.org/entity/Q123 -> Q123"""
    return str(uri).rsplit("/", 1)[-1]


def detalle_juego(q):
    """Datos de un videojuego en Wikidata: imagen, distribuidoras, plataformas, géneros,
    premios, sitio web y artículo de Wikipedia en español."""
    consulta = f"""
    SELECT ?prop ?valor ?valorLabel WHERE {{
      VALUES ?juego {{ wd:{q} }}
      {{ ?juego wdt:P18  ?valor . BIND("imagen" AS ?prop) }}
      UNION {{ ?juego wdt:P123 ?valor . BIND("distribuidora" AS ?prop) }}
      UNION {{ ?juego wdt:P400 ?valor . BIND("plataforma" AS ?prop) }}
      UNION {{ ?juego wdt:P136 ?valor . BIND("genero" AS ?prop) }}
      UNION {{ ?juego wdt:P166 ?valor . BIND("premio" AS ?prop) }}
      UNION {{ ?juego wdt:P178 ?valor . BIND("desarrolladora" AS ?prop) }}
      UNION {{ ?juego wdt:P856 ?valor . BIND("web" AS ?prop) }}
      UNION {{ ?juego wdt:P495 ?valor . BIND("pais" AS ?prop) }}
      UNION {{ ?juego wdt:P404 ?valor . BIND("modo" AS ?prop) }}
      UNION {{ ?valor schema:about ?juego ; schema:isPartOf <https://es.wikipedia.org/> .
               BIND("wikipedia" AS ?prop) }}
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en,mul". }}
    }}"""
    res = {}
    for f in sparql(consulta):
        res.setdefault(f["prop"], [])
        item = {"uri": f["valor"], "label": f.get("valorLabel", f["valor"])}
        if item not in res[f["prop"]]:
            res[f["prop"]].append(item)
    return res


def otros_juegos_de(q_desarrolladora, excluir=()):
    """Videojuegos de una desarrolladora en Wikidata que todavía no están en GameGraph."""
    consulta = f"""
    SELECT ?juego ?juegoLabel (MIN(?fecha) AS ?lanzamiento) WHERE {{
      ?juego wdt:P31 wd:Q7889 ; wdt:P178 wd:{q_desarrolladora} ; wdt:P577 ?fecha .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "es,en,mul". }}
    }}
    GROUP BY ?juego ?juegoLabel
    ORDER BY DESC(?lanzamiento)"""
    excluir = set(excluir)
    return [f for f in sparql(consulta) if qid(f["juego"]) not in excluir]


# --------------------------------------------------------------------------- API REST
def buscar(texto, limite=7):
    return _get(API, {"action": "wbsearchentities", "search": texto, "language": "en",
                      "type": "item", "limit": limite, "format": "json"})["search"]


def entidades(ids, props="claims|labels|aliases"):
    """wbgetentities admite hasta 50 ids por petición."""
    ids, res = list(ids), {}
    for i in range(0, len(ids), 50):
        time.sleep(1)
        res.update(_get(API, {"action": "wbgetentities", "ids": "|".join(ids[i:i + 50]),
                              "props": props, "languages": "es|en|mul",
                              "format": "json"})["entities"])
    return res


def valores(entidad, prop):
    """Valores de una propiedad (claim) de una entidad devuelta por wbgetentities."""
    out = []
    for c in entidad.get("claims", {}).get(prop, []):
        v = c["mainsnak"].get("datavalue", {}).get("value")
        if isinstance(v, dict) and "id" in v:
            out.append(v["id"])
        elif isinstance(v, dict) and "time" in v:
            out.append(v["time"])
    return out


def normalizar(texto):
    return " ".join(str(texto).replace("’", "'").lower().split())


def nombres(entidad):
    """Etiquetas y alias (es, en y multilingüe) de una entidad, normalizados."""
    out = set()
    for idioma in ("es", "en", "mul"):
        out.add(normalizar(entidad.get("labels", {}).get(idioma, {}).get("value", "")))
        out |= {normalizar(a["value"]) for a in entidad.get("aliases", {}).get(idioma, [])}
    return out - {""}
