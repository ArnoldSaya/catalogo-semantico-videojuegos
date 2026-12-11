"""Lógica semántica: carga del grafo RDF, consultas SPARQL e integración con Wikidata."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import requests
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, XSD

BASE = Path(__file__).resolve().parent.parent
DATOS = BASE / "datos"
CONSULTAS = BASE / "consultas"
CACHE = DATOS / "cache_wikidata.json"
ENLACES_GENERADOS = DATOS / "enlaces_wikidata.ttl"

EX = Namespace("https://ejemplo.org/videojuegos#")
WD = Namespace("http://www.wikidata.org/entity/")
WDX = Namespace("https://ejemplo.org/wikidata-importado#")
ENDPOINT = "https://query.wikidata.org/sparql"
# Wikidata exige un User-Agent descriptivo (política de uso del servicio).
USER_AGENT = "CatalogoSemanticoVideojuegos/3.0 (proyecto academico Web Semantica; python-requests)"


# ----------------------------------------------------------------- grafo local
def cargar_grafo(incluir_enlaces_generados: bool = True) -> Graph:
    g = Graph()
    g.bind("ex", EX); g.bind("wd", WD); g.bind("wdx", WDX); g.bind("owl", OWL)
    g.parse(DATOS / "catalogo.ttl", format="turtle")
    g.parse(DATOS / "alineacion.ttl", format="turtle")
    if incluir_enlaces_generados and ENLACES_GENERADOS.exists():
        g.parse(ENLACES_GENERADOS, format="turtle")
    return g


def leer_consulta(nombre: str) -> str:
    return (CONSULTAS / nombre).read_text(encoding="utf-8")


def consultas_locales() -> dict[str, str]:
    """Devuelve {nombre_archivo: texto} de las consultas sobre el grafo propio."""
    return {p.name: p.read_text(encoding="utf-8")
            for p in sorted(CONSULTAS.glob("0*.rq"))}


def ejecutar(g: Graph, consulta: str, bindings: dict | None = None):
    """Ejecuta SELECT/ASK/CONSTRUCT y devuelve (tipo, columnas, filas | grafo | bool)."""
    res = g.query(consulta, initBindings=bindings or {})
    if res.type == "ASK":
        return "ASK", [], bool(res.askAnswer)
    if res.type == "CONSTRUCT":
        return "CONSTRUCT", [], res.graph
    cols = [str(v) for v in res.vars]
    filas = [[_texto(v) for v in fila] for fila in res]
    return "SELECT", cols, filas


def _texto(v):
    if v is None:
        return ""
    if isinstance(v, Literal):
        return v.toPython() if v.datatype in (XSD.integer, XSD.boolean) else str(v)
    return str(v)


def opciones(g: Graph, clase: URIRef) -> dict[str, URIRef]:
    """{nombre visible: URI} de los individuos de una clase (para filtros de la interfaz)."""
    q = "SELECT ?s ?n WHERE { ?s a ?c ; <https://ejemplo.org/videojuegos#nombre> ?n } ORDER BY ?n"
    return {str(n): s for s, n in g.query(q, initBindings={"c": clase})}


CONSULTA_CATALOGO = """
PREFIX ex: <https://ejemplo.org/videojuegos#>
SELECT ?juego ?titulo ?fecha ?desarrollador ?editora ?genero ?multijugador
       (GROUP_CONCAT(DISTINCT ?plat; separator=", ") AS ?plataformas)
WHERE {
  ?juego a ex:Videojuego ; ex:titulo ?titulo ; ex:fechaLanzamiento ?fecha ;
         ex:desarrolladoPor ?dev ; ex:publicadoPor/ex:nombre ?editora ;
         ex:perteneceAGenero ?gen ; ex:multijugador ?multijugador ;
         ex:disponibleEn/ex:nombre ?plat .
  ?dev ex:nombre ?desarrollador . ?gen ex:nombre ?genero .
  %FILTROS%
}
GROUP BY ?juego ?titulo ?fecha ?desarrollador ?editora ?genero ?multijugador
ORDER BY ?titulo
"""


def buscar_catalogo(g: Graph, plataforma=None, genero=None, desarrollador=None,
                    desde_anio: int | None = None, solo_multijugador=False):
    """Búsqueda parametrizada. Los valores se pasan con initBindings (sin concatenar texto del usuario)."""
    filtros, b = [], {}
    if plataforma is not None:
        filtros.append("?juego ex:disponibleEn ?platFiltro ."); b["platFiltro"] = plataforma
    if genero is not None:
        b["gen"] = genero
    if desarrollador is not None:
        b["dev"] = desarrollador
    if desde_anio:
        filtros.append(f"FILTER(YEAR(?fecha) >= {int(desde_anio)})")
    if solo_multijugador:
        filtros.append("FILTER(?multijugador = true)")
    q = CONSULTA_CATALOGO.replace("%FILTROS%", "\n  ".join(filtros))
    return ejecutar(g, q, b)


# ----------------------------------------------------------------- Wikidata
def _steam_ids(g: Graph) -> dict[str, URIRef]:
    return {str(o): s for s, o in g.subject_objects(EX.steamAppId)}


def consultar_wikidata(g: Graph, usar_cache_si_falla: bool = True, timeout: int = 40):
    """Consulta el endpoint SPARQL de Wikidata por Steam App ID.
    Devuelve (filas, origen, consulta) donde origen es 'en vivo' o 'caché (fecha)'."""
    ids = _steam_ids(g)
    valores = " ".join(f'"{i}"' for i in sorted(ids, key=int))
    consulta = leer_consulta("wikidata_por_steam.rq").replace("__VALUES__", valores)
    try:
        r = requests.get(ENDPOINT, params={"query": consulta, "format": "json"},
                         headers={"User-Agent": USER_AGENT,
                                  "Accept": "application/sparql-results+json"},
                         timeout=timeout)
        r.raise_for_status()
        filas = [{k: v["value"] for k, v in b.items()} for b in r.json()["results"]["bindings"]]
        CACHE.write_text(json.dumps({"fecha": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                                     "filas": filas}, ensure_ascii=False, indent=2), encoding="utf-8")
        return filas, "en vivo", consulta
    except (requests.RequestException, ValueError, KeyError) as e:
        if usar_cache_si_falla and CACHE.exists():
            datos = json.loads(CACHE.read_text(encoding="utf-8"))
            return datos["filas"], f"caché del {datos['fecha']} (sin conexión: {type(e).__name__})", consulta
        raise RuntimeError(f"No se pudo consultar Wikidata ({type(e).__name__}). Revise su conexión a Internet.") from e


def _partes(valor: str) -> list[str]:
    return sorted({p for p in (valor or "").split("|") if p})


def integrar(g: Graph, filas: list[dict]) -> tuple[Graph, list[dict]]:
    """Convierte las filas de Wikidata en triples RDF y valida contra el catálogo propio.

    Reglas de vinculación (justificación semántica, no por nombre):
      * owl:sameAs juego -> wd:Q... solo si el Steam App ID local coincide con wdt:P1733.
      * owl:sameAs empresa -> wd:Q... solo si es desarrolladora del MISMO juego ya vinculado
        y su nombre coincide con la etiqueta en inglés de Wikidata.
    """
    ids = _steam_ids(g)
    nuevo = Graph()
    nuevo.bind("ex", EX); nuevo.bind("wd", WD); nuevo.bind("wdx", WDX); nuevo.bind("owl", OWL)
    informe = []
    for f in filas:
        juego = ids.get(f["steam"])
        if juego is None:
            continue
        item = URIRef(f["item"])
        nuevo.add((juego, OWL.sameAs, item))
        nuevo.add((item, RDFS.label, Literal(f.get("itemLabel", ""), lang="en")))
        plataformas, generos = _partes(f.get("plataformas")), _partes(f.get("generos"))
        for p in plataformas:
            nuevo.add((item, WDX.plataforma, Literal(p, lang="es")))
        for gen in generos:
            nuevo.add((item, WDX.genero, Literal(gen, lang="es")))
        nuevo.add((item, WDX.numeroPlataformas, Literal(len(plataformas))))
        if f.get("sitioWeb"):
            nuevo.add((item, WDX.sitioWeb, URIRef(f["sitioWeb"])))
        fecha_wd = (f.get("fechaPublicacion") or "")[:10]
        if fecha_wd:
            nuevo.add((item, WDX.fechaPublicacion, Literal(fecha_wd, datatype=XSD.date)))

        # validación de desarrollador y vinculación de la empresa
        dev_local = g.value(juego, EX.desarrolladoPor)
        nombre_dev = str(g.value(dev_local, EX.nombre)) if dev_local else ""
        # cada desarrollador llega como "URI^etiqueta" para no perder el emparejamiento
        pares = [x.split("^", 1) for x in _partes(f.get("desarrolladores")) if "^" in x]
        etiquetas = [e for _, e in pares]
        dev_ok = False
        for uri, etiqueta in pares:
            if nombre_dev and _normal(etiqueta).startswith(_normal(nombre_dev)):
                dev_ok = True
                nuevo.add((dev_local, OWL.sameAs, URIRef(uri)))
        fecha_local = str(g.value(juego, EX.fechaLanzamiento))
        plats_local = sorted(str(g.value(p, EX.nombre)) for p in g.objects(juego, EX.disponibleEn))
        informe.append({
            "juego": str(g.value(juego, EX.titulo)),
            "wikidata": str(item).rsplit("/", 1)[-1],
            "steam": f["steam"],
            "fecha_local": fecha_local, "fecha_wikidata": fecha_wd,
            "anio_coincide": fecha_local[:4] == fecha_wd[:4] if fecha_wd else None,
            "desarrollador_local": nombre_dev,
            "desarrollador_wikidata": ", ".join(e for e in etiquetas if e),
            "desarrollador_coincide": dev_ok,
            "plataformas_locales": ", ".join(plats_local),
            "plataformas_wikidata": ", ".join(plataformas),
            "generos_wikidata": ", ".join(generos),
            "sitio_web": f.get("sitioWeb", ""),
        })
    return nuevo, sorted(informe, key=lambda x: x["juego"])


def _normal(s: str) -> str:
    return "".join(c for c in s.lower() if c.isalnum())


def guardar_enlaces(nuevo: Graph) -> Path:
    cabecera = ("# Archivo GENERADO por la aplicación a partir de Wikidata.\n"
                "# owl:sameAs se crea solo cuando el Steam App ID local coincide con wdt:P1733.\n")
    ENLACES_GENERADOS.write_text(cabecera + nuevo.serialize(format="turtle"), encoding="utf-8")
    return ENLACES_GENERADOS


def juegos_sin_vincular(g: Graph) -> list[str]:
    q = """PREFIX ex: <https://ejemplo.org/videojuegos#>
    PREFIX owl: <http://www.w3.org/2002/07/owl#>
    SELECT ?t WHERE { ?j a ex:Videojuego ; ex:titulo ?t .
      FILTER NOT EXISTS { ?j owl:sameAs ?x . FILTER(STRSTARTS(STR(?x), "http://www.wikidata.org/entity/")) } }
    ORDER BY ?t"""
    return [str(r[0]) for r in g.query(q)]


# ----------------------------------------------------------------- ontología
def resumen_ontologia(g: Graph) -> dict[str, list[list[str]]]:
    def tabla(tipo):
        q = """SELECT ?e ?label ?comment ?dom ?ran WHERE { ?e a ?tipo .
               OPTIONAL { ?e rdfs:label ?label } OPTIONAL { ?e rdfs:comment ?comment }
               OPTIONAL { ?e rdfs:domain ?dom } OPTIONAL { ?e rdfs:range ?ran }
               FILTER(STRSTARTS(STR(?e), "https://ejemplo.org/videojuegos#")) } ORDER BY ?e"""
        filas = {}
        for e, l, c, d, r in g.query(q, initNs={"rdfs": RDFS}, initBindings={"tipo": tipo}):
            filas[str(e)] = [_corto(e), str(l or ""), _corto(d), _corto(r), str(c or "")]
        return list(filas.values())
    return {"Clases": tabla(OWL.Class), "Propiedades de objeto": tabla(OWL.ObjectProperty),
            "Propiedades de datos": tabla(OWL.DatatypeProperty)}


def _corto(u) -> str:
    if u is None:
        return ""
    s = str(u)
    for pref, ns in (("ex:", str(EX)), ("xsd:", str(XSD))):
        if s.startswith(ns):
            return pref + s[len(ns):]
    return s


def estadisticas(g: Graph) -> dict[str, int]:
    def contar(c):
        return len(set(g.subjects(RDF.type, c)))
    return {"Triples": len(g), "Videojuegos": contar(EX.Videojuego), "Empresas": len(set(g.subjects(RDF.type, EX.Desarrollador)) | set(g.subjects(RDF.type, EX.EmpresaEditora))),
            "Plataformas": contar(EX.Plataforma), "Géneros": contar(EX.Genero), "Sagas": contar(EX.Saga),
            "Individuos": contar(OWL.NamedIndividual)}
