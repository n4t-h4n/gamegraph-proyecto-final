# Guion del video de demostración – GameGraph

**Duración objetivo:** 6 a 7 minutos (el examen pide de 5 a 8).
**Presenta:** Marcelo Vieri Silva Cabrera.
**Qué grabar:** la pantalla completa con tu voz. El video debe mostrar la aplicación funcionando de verdad, no solo diapositivas.

---

## Antes de grabar (5 minutos)

1. Abre una terminal en la carpeta del proyecto y ejecuta:
   ```
   streamlit run app.py
   ```
   Se abre el navegador en `http://localhost:8501`.
2. Deja abiertos también:
   - **Protégé**, con `ontologia/gamegraph.owl` y el razonador HermiT iniciado (*Reasoner → HermiT → Start reasoner*).
   - **VS Code** (o el Bloc de notas) con `datos/gamegraph.ttl`.
   - Una terminal en la carpeta del proyecto.
3. Para grabar:
   - **Opción fácil:** Xbox Game Bar. Presiona **Win + Alt + R** para empezar y para terminar. El video se guarda en *Videos → Capturas*.
     Ojo: Game Bar graba **una sola ventana**. Si quieres cambiar entre el navegador, Protégé y la terminal sin perder nada, usa OBS.
   - **Opción completa:** OBS Studio, con una fuente *Captura de pantalla* y el micrófono.
4. Cierra WhatsApp, Spotify y notificaciones.

---

## Guion por escenas

### Escena 1 – Problema y objetivo (0:00 – 0:50)
**Pantalla:** aplicación, sección **Inicio**.
> "Hola, soy Marcelo Vieri Silva Cabrera y este es mi proyecto final de Web Semántica y Ontologías: **GameGraph**, un explorador semántico de videojuegos.
> El problema es que la información de videojuegos está repartida: las tiendas tienen las plataformas, las enciclopedias tienen la desarrolladora y los premios, y los sitios de reseñas tienen las opiniones. Cada una usa su propio formato, y no hay forma de hacer preguntas que crucen esas fuentes.
> El objetivo es representar ese conocimiento con una ontología OWL y datos RDF, consultarlo con SPARQL e integrarlo con una fuente externa, que en este caso es **Wikidata**."

Señala las métricas: 700 triples, 14 videojuegos y 36 enlaces `owl:sameAs`. Luego el diagrama de arquitectura:
> "La aplicación está hecha en Streamlit, usa RDFLib para el grafo y consulta Wikidata por su endpoint SPARQL."

### Escena 2 – La ontología en Protégé (0:50 – 1:50)
**Pantalla:** Protégé.
1. Pestaña **Active ontology**: "Tiene 10 clases, 10 propiedades de objeto, 16 de datos y 67 individuos."
2. **Entities → Classes → Videojuego**: "Videojuego es la clase central. Tiene dos restricciones: todo videojuego tiene alguna desarrolladora y está disponible en alguna plataforma. Plataforma tiene dos subclases, Consola y Computadora."
3. **Object properties → desarrollado por**: "Tiene dominio Videojuego y rango Desarrolladora, y su inversa es *desarrolla*. *esSubgeneroDe* es transitiva."
4. **Individuals → FromSoftware**: "Esto en amarillo lo deduce el razonador HermiT: que FromSoftware *desarrolla* estos 5 juegos. Yo nunca lo escribí; sale de la propiedad inversa. Además, HermiT dice que la ontología es consistente."

### Escena 3 – Representación RDF (1:50 – 2:30)
**Pantalla:** `datos/gamegraph.ttl` en el editor, en la parte de `gg:EldenRing`.
> "Los datos están en Turtle. Cada recurso tiene su URI, por ejemplo `gg:EldenRing`. Su tipo se declara con `a gg:Videojuego`, y sus atributos llevan tipo de dato, como la fecha en xsd:date. Las relaciones apuntan a otros recursos: desarrolladoPor FromSoftware, tieneGenero RolDeAccion."

Luego abre `enlaces/enlaces_wikidata.ttl`:
> "Y aquí están los enlaces `owl:sameAs` con Wikidata. No los escribí a mano: los genera un programa con reglas, que muestro más adelante."

### Escena 4 – Consultas SPARQL (2:30 – 3:40)
**Pantalla:** aplicación, sección **Consultas SPARQL**.
1. Elige **02 · Juegos de un género incluyendo sus subgéneros** → **Ejecutar**.
   > "Esta consulta busca juegos de Acción usando la ruta `esSubgeneroDe*`. Por eso aparece Hollow Knight, que es Metroidvania, un subgénero de Acción-aventura, que a su vez es de Acción."
2. Elige **04 · Recomendaciones** → **Ejecutar**.
   > "Esta recomienda juegos parecidos a Elden Ring: suma puntos por saga, desarrolladora y géneros compartidos. Usa UNION, BIND, SUM y GROUP_CONCAT."
3. Elige **07 · CONSTRUCT** → **Ejecutar**.
   > "Esta genera un grafo nuevo con el vocabulario schema.org. Así otros sistemas pueden entender mis datos."
4. Menciona la **06 (ASK)**:
   > "También hay una consulta ASK, que responde verdadero o falso. En total son 8 consultas, guardadas en la carpeta `consultas`."

### Escena 5 – Funcionalidades de la aplicación (3:40 – 4:40)
1. **Buscar juegos**: filtra Género = *Acción* y Plataforma = *Nintendo Switch*.
   > "Cada filtro se convierte en una consulta SPARQL. Aquí se puede ver la consulta generada." (Abre *Ver la consulta SPARQL generada*.)
2. Elige un juego y pulsa **Abrir ficha**. Luego abre la ficha de **Elden Ring**.
   > "A la izquierda están mis datos, consultados con SPARQL local. A la derecha, los datos de Wikidata, consultados en vivo: la distribuidora Bandai Namco, 37 premios y el artículo de Wikipedia. Nada de eso está en mi grafo."

### Escena 6 – Integración con la fuente externa (4:40 – 6:00)
1. En la misma ficha, baja hasta **Integración: ¿qué dice cada fuente?**
   > "Aquí se ve la integración. Los valores de Wikidata se traducen a mis recursos con los enlaces `owl:sameAs`. En 5 plataformas coinciden las dos fuentes, y Wikidata además tiene Nintendo Switch 2."
2. Abre la ficha de **Super Mario Odyssey**.
   > "Este juego no tiene enlace. Wikidata dice que lo desarrolló *Nintendo*, la empresa matriz, y yo tengo *Nintendo EPD*, su estudio interno. Son entidades distintas, y mi regla no enlaza por un nombre parecido."
3. Sección **Importar desde Wikidata** → elige **FromSoftware**.
   > "La aplicación le pregunta al endpoint de Wikidata qué juegos de FromSoftware no tengo." Elige **Armored Core VI** → **Vista previa** → **Importar**.
   > "El juego se convierte a mi ontología y queda conectado con mis recursos: FromSoftware y las plataformas, gracias a los enlaces. Ya aparece en el buscador."
   Vuelve a **Buscar juegos** y muestra que aparece Armored Core VI.
4. Sección **Alineación y enlaces**:
   > "Equivalencias solo donde el significado es idéntico, como Videojuego y schema:VideoGame. Donde el término externo es más general uso subclase o subpropiedad. Con el razonador, los 14 juegos pasan a ser schema:VideoGame, y puedo consultar mis datos con las propiedades de Wikidata."

### Escena 7 – Pruebas y conclusiones (6:00 – 6:50)
**Pantalla:** terminal → `python src/pruebas.py`.
> "Además hay 15 pruebas automáticas, y pasan todas."

**Conclusión** (vuelve a Inicio):
> "En conclusión, la ontología permitió representar jerarquías y relaciones que una tabla no captura. SPARQL resolvió las búsquedas y las recomendaciones, y los enlaces `owl:sameAs` permitieron integrar Wikidata sin copiar sus datos. Lo más importante que aprendí es que cada enlace o equivalencia debe estar justificado: si no, el razonador deduce cosas falsas. El código está en GitHub. Gracias."

---

## Después de grabar
1. Revisa que dure entre 5 y 8 minutos y que se escuche bien.
2. Súbelo a **YouTube como "No listado"** o a **Google Drive**. En Drive: *Compartir → Cualquier persona con el enlace → Lector*.
3. Copia el enlace para la entrega en Classroom.
4. Para que no queden datos de prueba en el repo, borra `datos/importados.ttl`. O déjalo: también sirve como evidencia de que la importación funciona.
