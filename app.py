"""Aplicación web (Streamlit): catálogo semántico de videojuegos integrado con Wikidata.
Ejecutar:  streamlit run app.py
"""
import pandas as pd
import streamlit as st
from rdflib import Graph

from src import semantica as s

st.set_page_config(page_title="Catálogo semántico de videojuegos", page_icon="🎮", layout="wide")


@st.cache_resource
def grafo_base():
    return s.cargar_grafo()


def recargar():
    grafo_base.clear()


g = grafo_base()
st.title("🎮 Catálogo semántico de videojuegos")
st.caption("Ontología OWL + datos RDF (Turtle) + SPARQL con RDFLib + integración con el endpoint SPARQL de Wikidata")

tab_inicio, tab_cat, tab_sparql, tab_wd, tab_onto = st.tabs(
    ["Inicio", "Buscar en el catálogo", "Consultas SPARQL", "Integración Wikidata", "Ontología"])

# ------------------------------------------------------------------ Inicio
with tab_inicio:
    st.subheader("Problema")
    st.write("La información de videojuegos (plataformas, géneros, empresas, sagas) está dispersa y con "
             "nombres inconsistentes entre tiendas y sitios. El catálogo representa ese conocimiento con una "
             "ontología, permite búsquedas semánticas con SPARQL y lo **valida y enriquece con Wikidata**, "
             "vinculando recursos mediante `owl:sameAs` solo cuando coincide un identificador fuerte (Steam App ID).")
    cols = st.columns(7)
    for c, (k, v) in zip(cols, s.estadisticas(g).items()):
        c.metric(k, v)
    st.image(str(s.BASE / "docs" / "ontologia.png"), caption="Modelo de la ontología")

# ------------------------------------------------------------------ Catálogo
with tab_cat:
    st.subheader("Búsqueda semántica parametrizada")
    plats, gens, devs = (s.opciones(g, s.EX.Plataforma), s.opciones(g, s.EX.Genero),
                         s.opciones(g, s.EX.Desarrollador))
    c1, c2, c3, c4, c5 = st.columns(5)
    p = c1.selectbox("Plataforma", ["(todas)"] + list(plats))
    ge = c2.selectbox("Género", ["(todos)"] + list(gens))
    d = c3.selectbox("Desarrollador", ["(todos)"] + list(devs))
    anio = c4.number_input("Lanzado desde", 2000, 2030, 2000)
    multi = c5.checkbox("Solo multijugador")
    _, cols_res, filas = s.buscar_catalogo(g, plats.get(p), gens.get(ge), devs.get(d), anio, multi)
    df = pd.DataFrame(filas, columns=cols_res).drop(columns=["juego"])
    st.write(f"**{len(df)}** videojuegos encontrados")
    st.dataframe(df, width="stretch", hide_index=True)
    with st.expander("Ver consulta SPARQL generada"):
        st.code(s.CONSULTA_CATALOGO, language="sparql")

# ------------------------------------------------------------------ SPARQL
with tab_sparql:
    st.subheader("Consultas SPARQL del proyecto")
    consultas = s.consultas_locales()
    nombre = st.selectbox("Consulta", list(consultas))
    texto = st.text_area("SPARQL (puedes editarla)", consultas[nombre], height=260)
    if st.button("Ejecutar consulta", type="primary"):
        try:
            tipo, cols_q, res = s.ejecutar(g, texto)
            if tipo == "ASK":
                st.success(f"ASK → {res}") if res else st.warning(f"ASK → {res}")
            elif tipo == "CONSTRUCT":
                st.info(f"Se construyó un grafo nuevo con {len(res)} triples")
                st.code(res.serialize(format="turtle"), language="turtle")
            else:
                st.dataframe(pd.DataFrame(res, columns=cols_q), width="stretch", hide_index=True)
                if not res and nombre.startswith("07"):
                    st.info("Ejecuta primero la integración en la pestaña «Integración Wikidata».")
        except Exception as e:  # consulta editada con errores de sintaxis
            st.error(f"Error en la consulta: {e}")

# ------------------------------------------------------------------ Wikidata
with tab_wd:
    st.subheader("Fuente externa: endpoint SPARQL de Wikidata")
    st.write("Se envían los Steam App ID del catálogo (`ex:steamAppId`) a `https://query.wikidata.org/sparql` "
             "y se buscan ítems con la misma propiedad `wdt:P1733`. Con cada coincidencia se genera "
             "`owl:sameAs`, se valida fecha y desarrollador, y se importan plataformas y géneros.")
    with st.expander("Consulta enviada a Wikidata"):
        st.code(s.leer_consulta("wikidata_por_steam.rq"), language="sparql")
    if st.button("Consultar Wikidata e integrar", type="primary"):
        with st.spinner("Consultando Wikidata..."):
            try:
                filas, origen, _ = s.consultar_wikidata(s.cargar_grafo(False))
                nuevo, informe = s.integrar(s.cargar_grafo(False), filas)
                s.guardar_enlaces(nuevo)
                recargar()
                st.session_state["wd"] = (origen, informe, nuevo.serialize(format="turtle"))
            except RuntimeError as e:
                st.error(str(e))
    if "wd" in st.session_state:
        origen, informe, ttl = st.session_state["wd"]
        g = grafo_base()
        st.success(f"Datos obtenidos ({origen}). {len(informe)} juegos vinculados.")
        df = pd.DataFrame(informe)
        st.markdown("**Validación datos propios vs Wikidata**")
        st.dataframe(df[["juego", "wikidata", "fecha_local", "fecha_wikidata", "anio_coincide",
                         "desarrollador_local", "desarrollador_wikidata", "desarrollador_coincide"]],
                     width="stretch", hide_index=True)
        st.markdown("**Enriquecimiento: plataformas y géneros según Wikidata**")
        st.dataframe(df[["juego", "plataformas_locales", "plataformas_wikidata", "generos_wikidata", "sitio_web"]],
                     width="stretch", hide_index=True)
        st.markdown("**Consulta integrada sobre el grafo combinado (07_integrada_wikidata.rq)**")
        _, c, f = s.ejecutar(g, s.leer_consulta("07_integrada_wikidata.rq"))
        st.dataframe(pd.DataFrame(f, columns=c), width="stretch", hide_index=True)
        st.caption("No vinculados (sin identificador fuerte; no se enlazan por similitud de nombre): "
                   + ", ".join(s.juegos_sin_vincular(g)))
        st.download_button("Descargar enlaces_wikidata.ttl", ttl, "enlaces_wikidata.ttl")
        with st.expander("Triples RDF generados"):
            st.code(ttl, language="turtle")

# ------------------------------------------------------------------ Ontología
with tab_onto:
    st.subheader("Clases y propiedades (leídas del propio grafo con SPARQL)")
    for titulo, filas in s.resumen_ontologia(g).items():
        st.markdown(f"**{titulo}**")
        st.dataframe(pd.DataFrame(filas, columns=["Recurso", "Etiqueta", "Dominio", "Rango", "Comentario"]),
                     width="stretch", hide_index=True)
    st.markdown("**Alineación con Wikidata y schema.org** (`datos/alineacion.ttl`)")
    st.code((s.DATOS / "alineacion.ttl").read_text(encoding="utf-8"), language="turtle")
