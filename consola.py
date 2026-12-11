"""Interfaz de consola: ejecuta las consultas SPARQL y la integración con Wikidata.

Uso:
  python consola.py            # menú interactivo
  python consola.py --todo     # ejecuta todo y guarda la evidencia en resultados/
"""
import sys
from src import semantica as s

SALIDA = s.BASE / "resultados"


def mostrar(nombre, texto, g):
    lineas = [f"=== {nombre} ===", texto.strip(), "--- Resultado ---"]
    tipo, cols, res = s.ejecutar(g, texto)
    if tipo == "ASK":
        lineas.append(f"ASK -> {res}")
    elif tipo == "CONSTRUCT":
        lineas.append(f"Grafo construido con {len(res)} triples:")
        lineas.append(res.serialize(format="turtle"))
    else:
        lineas.append(" | ".join(cols))
        lineas += [" | ".join(map(str, f)) for f in res]
        lineas.append(f"({len(res)} filas)")
    salida = "\n".join(lineas)
    print(salida + "\n")
    return salida


def integrar(g):
    filas, origen, _ = s.consultar_wikidata(g)
    nuevo, informe = s.integrar(g, filas)
    ruta = s.guardar_enlaces(nuevo)
    texto = [f"=== Integración Wikidata ({origen}) ===",
             f"Filas recibidas: {len(filas)} | triples generados: {len(nuevo)} | archivo: {ruta.name}"]
    for r in informe:
        texto.append(f"- {r['juego']} -> {r['wikidata']} | año {r['fecha_local'][:4]} vs {r['fecha_wikidata'][:4]} "
                     f"({'OK' if r['anio_coincide'] else 'DIFERENTE'}) | dev: {r['desarrollador_wikidata']} "
                     f"({'OK' if r['desarrollador_coincide'] else 'revisar'}) | plataformas Wikidata: {r['plataformas_wikidata']}")
    g2 = s.cargar_grafo()
    texto.append("Sin vincular (sin Steam App ID, no se enlaza por nombre): " + ", ".join(s.juegos_sin_vincular(g2)))
    print("\n".join(texto) + "\n")
    texto.append(mostrar("07_integrada_wikidata.rq", s.leer_consulta("07_integrada_wikidata.rq"), g2))
    return "\n".join(texto)


def todo():
    SALIDA.mkdir(exist_ok=True)
    g = s.cargar_grafo(incluir_enlaces_generados=False)
    print("Triples cargados:", len(g))
    for nombre, texto in s.consultas_locales().items():
        if nombre.startswith("07"):
            continue
        (SALIDA / nombre.replace(".rq", ".txt")).write_text(mostrar(nombre, texto, g), encoding="utf-8")
    try:
        (SALIDA / "integracion_wikidata.txt").write_text(integrar(g), encoding="utf-8")
    except RuntimeError as e:
        print("AVISO:", e)


def menu():
    g = s.cargar_grafo()
    consultas = list(s.consultas_locales().items())
    while True:
        print("\nCatálogo semántico de videojuegos")
        for i, (n, _) in enumerate(consultas, 1):
            print(f"  {i}. {n}")
        print("  w. Consultar Wikidata e integrar\n  q. Salir")
        op = input("Opción: ").strip().lower()
        if op == "q":
            break
        if op == "w":
            try:
                integrar(g); g = s.cargar_grafo()
            except RuntimeError as e:
                print("AVISO:", e)
        elif op.isdigit() and 1 <= int(op) <= len(consultas):
            mostrar(*consultas[int(op) - 1], g)


if __name__ == "__main__":
    todo() if "--todo" in sys.argv else menu()
