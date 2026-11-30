from pathlib import Path
from rdflib import Graph, Namespace, Literal, RDF, OWL

BASE = Path(__file__).resolve().parent
EX = Namespace('https://ejemplo.org/videojuegos#')
EXT = Namespace('https://ejemplo.org/catalogo-prueba#')
g = Graph()
for archivo in ('catalogo.ttl', 'catalogo_externo.ttl', 'enlaces.ttl'):
    g.parse(BASE / archivo, format='turtle')
print('Triples cargados:', len(g))
print('\nConsulta 1: videojuegos, desarrollador, género y plataforma')
consulta = '''
PREFIX ex: <https://ejemplo.org/videojuegos#>
SELECT ?titulo ?desarrollador ?genero ?plataforma WHERE {
 ?juego a ex:Videojuego ; ex:titulo ?titulo ;
   ex:desarrolladoPor/ex:nombre ?desarrollador ;
   ex:perteneceAGenero/ex:nombre ?genero ;
   ex:disponibleEn/ex:nombre ?plataforma .
} ORDER BY ?titulo ?plataforma
'''
filas = list(g.query(consulta))
for fila in filas:
    print(' | '.join(map(str, fila)))
assert len(filas) == 6
print('\nConsulta 2: identidad y título externo')
for fila in g.query('''PREFIX ex: <https://ejemplo.org/videojuegos#>
PREFIX ext: <https://ejemplo.org/catalogo-prueba#>
PREFIX owl: <http://www.w3.org/2002/07/owl#>
SELECT ?local ?externo WHERE {
 ?j owl:sameAs ?otro ; ex:titulo ?local .
 ?otro ext:gameTitle ?externo .
}'''):
    print(' | '.join(map(str, fila)))
assert (EX.Portal2, OWL.sameAs, EXT.Portal2) in g
print('\nManipulación temporal del grafo:')
triple = (EX.Dota2, EX.identificadorExterno, Literal('PRUEBA-001'))
assert triple not in g
g.add(triple)
assert triple in g
print('Triple agregado:', g.value(EX.Dota2, EX.identificadorExterno))
g.remove(triple)
assert triple not in g
print('Triple eliminado. Datos originales intactos.')
print('Videojuegos:', len(set(g.subjects(RDF.type, EX.Videojuego))))
print('Pruebas correctas.')
