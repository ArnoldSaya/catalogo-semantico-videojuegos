"""Pruebas automáticas: python -m pytest -q   (o python tests/test_proyecto.py)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from rdflib import Graph, URIRef
from rdflib.namespace import OWL, RDF
from src import semantica as s


def grafo():
    return s.cargar_grafo(incluir_enlaces_generados=False)


def test_ontologia_minimos():
    g = grafo()
    assert len(set(g.subjects(RDF.type, OWL.Class))) >= 5
    assert len(set(g.subjects(RDF.type, OWL.ObjectProperty))) >= 3
    assert len(set(g.subjects(RDF.type, OWL.DatatypeProperty))) >= 3
    assert len(set(g.subjects(RDF.type, OWL.NamedIndividual))) >= 5


def test_owl_equivale_a_ttl():
    owl = Graph().parse(s.BASE / "ontologia" / "ontologia.owl", format="xml")
    assert len(owl) == len(grafo())


def test_consultas():
    g = grafo()
    r = {n: s.ejecutar(g, t) for n, t in s.consultas_locales().items() if not n.startswith("07")}
    assert len(r["01_catalogo_select.rq"][2]) == 13
    assert {f[0] for f in r["02_filtro_switch_multijugador.rq"][2]} == {"Minecraft", "Terraria", "Stardew Valley"}
    assert ["Portal 2", "Portal", "Portal"] in [f for f in r["03_optional_sagas.rq"][2]]
    assert r["04_agregacion_genero.rq"][2][0][:2] == ["RPG", 3]
    assert r["05_ask_valve_ps5.rq"][2] is False
    assert len(r["06_construct_similares.rq"][2]) > 0


def test_busqueda_parametrizada():
    g = grafo()
    _, _, filas = s.buscar_catalogo(g, plataforma=s.EX.PS5, genero=s.EX.RPG)
    assert {f[1] for f in filas} == {"Cyberpunk 2077", "Elden Ring", "The Witcher 3: Wild Hunt"}


def test_integracion_con_fila_de_ejemplo():
    """Fila con la forma que devuelve Wikidata (fixture de prueba, no datos reales de producción)."""
    g = grafo()
    fila = {"steam": "620", "item": "http://www.wikidata.org/entity/Q279446", "itemLabel": "Portal 2",
            "fechaPublicacion": "2011-04-19T00:00:00Z", "desarrolladores": "http://www.wikidata.org/entity/Q_PRUEBA^Valve Corporation", "generos": "videojuego de lógica",
            "plataformas": "Microsoft Windows|Linux"}
    nuevo, informe = s.integrar(g, [fila])
    assert (s.EX.Portal2, OWL.sameAs, URIRef(fila["item"])) in nuevo
    assert informe[0]["anio_coincide"] and informe[0]["desarrollador_coincide"]
    assert (s.EX.Valve, OWL.sameAs, URIRef("http://www.wikidata.org/entity/Q_PRUEBA")) in nuevo


if __name__ == "__main__":
    for nombre, f in list(globals().items()):
        if nombre.startswith("test_"):
            f(); print("OK", nombre)
