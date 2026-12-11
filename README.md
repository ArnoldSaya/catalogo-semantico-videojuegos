# Catálogo semántico de videojuegos — Proyecto Final

**Curso:** Web Semántica y Ontologías · Universidad La Salle · Semestre 2026-2
**Docente:** Josue Miguel Flores Parra
**Integrantes:** _Saya Ramos Arnold Daniel, Panta Huaracha Enyelbert Anderson, Vizarreta Checya Carlos Adrian
_

> Repositorio exclusivo del **examen final**. Integra y corrige el trabajo de los avances, desarrollados en:
> **https://github.com/vizarreta/catalogo-semantico-videojuegos** (repositorio de avances).

## Problema
La información de videojuegos (plataformas, géneros, empresas, sagas) está dispersa en tiendas y sitios con
nombres e identificadores distintos. Este proyecto representa ese conocimiento con una ontología OWL y datos RDF,
permite búsquedas semánticas con SPARQL y **valida y enriquece** el catálogo con el endpoint SPARQL de **Wikidata**,
vinculando recursos con `owl:sameAs` solo cuando coincide un identificador fuerte (Steam App ID, `wdt:P1733`).

## Estructura
| Ruta | Contenido |
|---|---|
| `ontologia/ontologia.owl` | Ontología completa en RDF/XML (abrir con Protégé) |
| `datos/catalogo.ttl` | Clases, propiedades e individuos en Turtle (13 videojuegos, 11 empresas, 5 plataformas, 9 géneros, 3 sagas) |
| `datos/alineacion.ttl` | `owl:equivalentClass`, `owl:equivalentProperty`, `owl:sameAs` con Wikidata y schema.org |
| `datos/enlaces_wikidata.ttl` | **Generado** por la app al consultar Wikidata |
| `datos/cache_wikidata.json` | **Generado**: última respuesta de Wikidata (respaldo sin conexión) |
| `consultas/*.rq` | 7 consultas SPARQL locales + consulta al endpoint de Wikidata |
| `src/semantica.py` | Lógica: carga del grafo, consultas, integración y validación |
| `app.py` | Aplicación web (Streamlit) |
| `consola.py` | Interfaz de consola (menú interactivo o `--todo`) |
| `generar_owl.py` | Regenera el `.owl` a partir de los `.ttl` |
| `tests/test_proyecto.py` | Pruebas automáticas |
| `resultados/` | Evidencia de ejecución de las consultas |
| `docs/` | Diagramas y capturas |

## Instalación y ejecución
Requiere Python 3.10+ y conexión a Internet para la integración con Wikidata (no requiere clave de API).
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt

streamlit run app.py            # aplicación web en http://localhost:8501
python consola.py               # menú de consola
python consola.py --todo        # ejecuta todas las consultas + Wikidata y guarda resultados/
python tests/test_proyecto.py   # pruebas
```

## Consultas SPARQL
| Archivo | Tipo | Propósito |
|---|---|---|
| `01_catalogo_select.rq` | SELECT + GROUP_CONCAT | Catálogo con desarrollador, género, año y plataformas |
| `02_filtro_switch_multijugador.rq` | FILTER | Multijugador en Nintendo Switch desde 2011 |
| `03_optional_sagas.rq` | OPTIONAL | Saga y precuela de cada juego |
| `04_agregacion_genero.rq` | GROUP BY / COUNT / HAVING | Juegos y plataformas por género |
| `05_ask_valve_ps5.rq` | ASK | ¿Hay juegos de Valve en PS5? |
| `06_construct_similares.rq` | CONSTRUCT | Genera relaciones `ex:similarA` |
| `07_integrada_wikidata.rq` | SELECT sobre grafo combinado | Datos propios + Wikidata |
| `wikidata_por_steam.rq` | Endpoint externo | Consulta enviada a `query.wikidata.org` |

## Fuente externa
Endpoint SPARQL público de Wikidata: `https://query.wikidata.org/sparql` (Alternativa B). No usa clave.
Se envía un `User-Agent` descriptivo, como exige la política de Wikidata.
