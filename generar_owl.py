"""Genera ontologia/ontologia.owl (RDF/XML, abrible en Protégé) a partir de los archivos Turtle."""
import warnings
from rdflib import Graph
warnings.filterwarnings("ignore", category=UserWarning)
from src.semantica import DATOS, BASE

g = Graph()
g.parse(DATOS / "catalogo.ttl", format="turtle")
g.parse(DATOS / "alineacion.ttl", format="turtle")
destino = BASE / "ontologia" / "ontologia.owl"
g.serialize(destino, format="pretty-xml")
print(f"Ontología escrita en {destino} ({len(g)} triples)")
