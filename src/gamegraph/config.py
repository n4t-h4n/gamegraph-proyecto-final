"""Rutas de archivos y espacios de nombres usados en todo el proyecto."""
from pathlib import Path
from rdflib import Namespace

RAIZ = Path(__file__).resolve().parents[2]

ONTOLOGIA_OWL = RAIZ / "ontologia" / "gamegraph.owl"
DATOS = RAIZ / "datos" / "gamegraph.ttl"            # ontología + datos propios
IMPORTADOS = RAIZ / "datos" / "importados.ttl"      # juegos importados desde Wikidata con la app
ALINEACION = RAIZ / "enlaces" / "alineacion_esquemas.ttl"
ENLACES = RAIZ / "enlaces" / "enlaces_wikidata.ttl"
CONSULTAS = RAIZ / "consultas"

GG = Namespace("http://gamegraph.org/ontologia#")
SCHEMA = Namespace("https://schema.org/")
WD = Namespace("http://www.wikidata.org/entity/")
WDT = Namespace("http://www.wikidata.org/prop/direct/")

PREFIJOS = """PREFIX gg:     <http://gamegraph.org/ontologia#>
PREFIX rdf:    <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
PREFIX rdfs:   <http://www.w3.org/2000/01/rdf-schema#>
PREFIX owl:    <http://www.w3.org/2002/07/owl#>
PREFIX xsd:    <http://www.w3.org/2001/XMLSchema#>
PREFIX schema: <https://schema.org/>
PREFIX wd:     <http://www.wikidata.org/entity/>
PREFIX wdt:    <http://www.wikidata.org/prop/direct/>
"""
