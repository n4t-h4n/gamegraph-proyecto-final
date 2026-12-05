# GameGraph – Proyecto final de Web Semántica y Ontologías

**Explorador semántico de videojuegos con ontologías, RDF, SPARQL e integración con Wikidata.**
Autor: **Marcelo Vieri Silva Cabrera** · Docente: Josue Miguel Flores Parra

> Este repositorio se usa solo para el examen final. Integra y amplía los avances del proyecto, que están en
> **https://github.com/n4t-h4n/gamegraph-web-semantica**.

## Qué es

GameGraph representa videojuegos, desarrolladoras, géneros, plataformas, sagas, premios, jugadores y reseñas con una **ontología OWL**, guarda los datos en **RDF/Turtle**, los consulta con **SPARQL** y los enlaza con **Wikidata** mediante `owl:sameAs`.
La aplicación web (Streamlit) permite:

- **Buscar** juegos por género (incluye subgéneros), plataforma, desarrolladora y año.
- **Ver una ficha integrada**: datos propios y datos de Wikidata consultados en vivo, con una tabla que muestra qué dice cada fuente.
- **Recibir recomendaciones** de juegos parecidos.
- **Ejecutar y editar** las consultas SPARQL del proyecto, incluso con razonamiento OWL-RL.
- **Importar** juegos nuevos desde Wikidata, convertidos a la ontología GameGraph.
- **Revisar** la alineación con schema.org y Wikidata, y los enlaces generados.

## Estructura

| Ruta | Contenido |
|---|---|
| `ontologia/gamegraph.owl` | Ontología guardada en Protégé 5.6.9 (10 clases, 10 propiedades de objeto, 16 de datos, 67 individuos) |
| `datos/gamegraph.ttl` | Ontología y datos en Turtle (626 triples) |
| `datos/importados.ttl` | Juegos importados desde Wikidata con la aplicación (se crea al importar) |
| `enlaces/alineacion_esquemas.ttl` | Correspondencias con schema.org y Wikidata (`owl:equivalentClass`, `owl:equivalentProperty`, `rdfs:subClassOf`, `rdfs:subPropertyOf`) |
| `enlaces/enlaces_wikidata.ttl` | 36 enlaces `owl:sameAs` generados (juegos, desarrolladoras, plataformas y géneros) |
| `consultas/*.rq` | 8 consultas SPARQL del proyecto (SELECT, FILTER, OPTIONAL, GROUP BY, ASK, CONSTRUCT) |
| `consultas/externas/*.rq` | Consultas al endpoint SPARQL de Wikidata |
| `app.py` | Aplicación web (Streamlit) |
| `src/gamegraph/` | Módulo principal: `grafo.py` (RDFLib), `wikidata.py` (fuente externa), `enlaces.py` (generación de enlaces), `config.py` |
| `src/generar_enlaces.py` | Vuelve a generar `enlaces/enlaces_wikidata.ttl` |
| `src/ejecutar_consultas.py` | Ejecuta las consultas SPARQL desde la consola |
| `src/pruebas.py` | 15 pruebas automáticas |
| `docs/Informe_Final_GameGraph.pdf` | Informe técnico final |
| `docs/Rubrica_Autoevaluacion.pdf` | Rúbrica respondida |
| `docs/Guion_Video.md` | Guion del video de demostración |
| `docs/capturas/` | Capturas de Protégé, de la aplicación y de la consola |

## Cómo ejecutarlo

Requisitos: **Python 3.10 o superior** y conexión a internet (para Wikidata).

```bash
git clone https://github.com/n4t-h4n/gamegraph-proyecto-final.git
cd gamegraph-proyecto-final
pip install -r requirements.txt

streamlit run app.py                 # aplicación web en http://localhost:8501
python src/ejecutar_consultas.py     # las 8 consultas SPARQL en consola (o: python src/ejecutar_consultas.py 4)
python src/pruebas.py                # 15 pruebas automáticas
python src/generar_enlaces.py        # vuelve a generar los enlaces owl:sameAs (consulta Wikidata)
```

Para ver la ontología en Protégé: *File → Open → `ontologia/gamegraph.owl`* y luego *Reasoner → HermiT → Start reasoner*.

## Fuente externa

[Wikidata](https://www.wikidata.org/): se usan su endpoint SPARQL `https://query.wikidata.org/sparql` y su API REST `https://www.wikidata.org/w/api.php`.
**No requieren clave de acceso**, así que el repositorio no guarda ninguna credencial.
Si Wikidata responde 429 (demasiadas peticiones), el código espera y reintenta solo.

## Tecnologías

Protégé 5.6.9 + HermiT · OWL 2 · RDF/Turtle · SPARQL 1.1 · Python · RDFLib · owlrl · requests · Streamlit · pandas
