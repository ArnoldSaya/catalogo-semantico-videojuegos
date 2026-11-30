# Catálogo semántico de videojuegos — Avance 2

## Ejecución
```bash
python -m pip install -r requirements.txt
python prueba.py
```
## Protégé
Abrir `ontologia.owl` con File > Open. Revisar Entities > Classes, Object properties, Data properties e Individuals. Guardar en RDF/XML si se realizan cambios. Capturar las seis clases y el individuo Portal2 con sus relaciones. Capturar también la terminal tras ejecutar `prueba.py`.

## Archivos
- ontologia.owl: esquema e individuos en RDF/XML.
- catalogo.ttl: mismo grafo en Turtle.
- catalogo_externo.ttl: segundo vocabulario de prueba, con alcance deliberadamente equivalente.
- enlaces.ttl: dos equivalencias de esquema y un enlace de identidad documentado.
- prueba.py: carga, SPARQL y manipulación temporal.
- resultado.txt: salida real de la ejecución.

El catálogo es una muestra curada inicial, no exhaustiva. El segundo vocabulario es local, no Wikidata. RDFLib consulta los triples explícitos; no se afirma que ejecute razonamiento OWL. Las URI ejemplo.org son identificadores ilustrativos.

## GitHub
Crear repositorio `catalogo-semantico-videojuegos`, copiar estos archivos y ejecutar:
```bash
git init
git add .
git commit -m "Avance 2: ontologia RDF y alineacion"
git branch -M main
git remote add origin URL_DE_TU_REPOSITORIO
git push -u origin main
```
Agregar las capturas reales y actualizar el informe antes de entregar.
