
import streamlit as st
import pandas as pd
import requests
import plotly.express as px
from datetime import date, timedelta

# Configuración de la página
st.set_page_config(
    page_title="NASA | Asteroides cercanos",
    page_icon="🌎",
    layout="wide"
)

# Paleta de colores
AZUL = "#1C4C9A"
GRIS = "#B9C3D1"
COLORES = ["#E69F00", "#56B4E9", "#009E73", "#0072B2"]

# Estilos
st.markdown("""
<style>
    .stApp {
        background-color: #F7F9FC;
    }
    h1, h2, h3 {
        color: #1C4C9A;
    }
    [data-testid="stMetric"] {
        background-color: white;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #B9C3D1;
    }
</style>
""", unsafe_allow_html=True)


# Función para consultar la API de NASA
@st.cache_data(ttl=3600)
def obtener_asteroides(token, fecha_inicio, fecha_fin):

    url = "https://api.nasa.gov/neo/rest/v1/feed"

    registros = []
    inicio = fecha_inicio

    while inicio <= fecha_fin:

        fin = min(inicio + timedelta(days=6), fecha_fin)

        parametros = {
            "start_date": inicio.isoformat(),
            "end_date": fin.isoformat(),
            "api_key": token
        }

        respuesta = requests.get(
            url,
            params=parametros,
            timeout=30
        )

        respuesta.raise_for_status()

        datos = respuesta.json()
        asteroides = datos.get("near_earth_objects", {})

        for fecha, objetos in asteroides.items():

            for objeto in objetos:

                acercamientos = objeto.get("close_approach_data", [])

                if not acercamientos:
                    continue

                acercamiento = acercamientos[0]

                diametro = objeto.get(
                    "estimated_diameter", {}
                ).get("kilometers", {})

                registros.append({
                    "nombre": objeto.get("name"),
                    "fecha": fecha,
                    "diametro_min_km": diametro.get(
                        "estimated_diameter_min"
                    ),
                    "diametro_max_km": diametro.get(
                        "estimated_diameter_max"
                    ),
                    "velocidad_kmh": float(
                        acercamiento.get(
                            "relative_velocity", {}
                        ).get("kilometers_per_hour", 0)
                    ),
                    "distancia_km": float(
                        acercamiento.get(
                            "miss_distance", {}
                        ).get("kilometers", 0)
                    ),
                    "potencialmente_peligroso": objeto.get(
                        "is_potentially_hazardous_asteroid"
                    )
                })

        inicio = fin + timedelta(days=1)

    df = pd.DataFrame(registros)

    if df.empty:
        return df

    df["fecha"] = pd.to_datetime(df["fecha"])

    df = df.drop_duplicates(
        subset=["nombre", "fecha"]
    )

    df["semana"] = (
        df["fecha"].dt.to_period("W").astype(str)
    )

    return df


# Encabezado
st.title("🌎 Análisis de asteroides cercanos a la Tierra")
st.write(
    "Exploración de objetos cercanos a nuestro planeta "
    "mediante información de la API NASA NeoWs."
)

st.caption(
    "Fuente: NASA Near Earth Object Web Service (NeoWs)"
)

# Configuración de fechas
fecha_hoy = date.today()
fecha_fin_default = fecha_hoy - timedelta(days=1)
fecha_inicio_default = fecha_fin_default - timedelta(days=49)

# Panel lateral
st.sidebar.header("Filtros de análisis")

rango_fechas = st.sidebar.date_input(
    "Selecciona el periodo de consulta",
    value=(fecha_inicio_default, fecha_fin_default),
    min_value=fecha_hoy - timedelta(days=365),
    max_value=fecha_fin_default
)

peligrosidad = st.sidebar.selectbox(
    "Nivel de peligrosidad",
    [
        "Todos",
        "Potencialmente peligrosos",
        "No peligrosos"
    ]
)

st.sidebar.info(
    "Los datos se consultan directamente desde la API de NASA. "
    "Las consultas se realizan en periodos de máximo 7 días."
)

# Validar rango de fechas
if not isinstance(rango_fechas, (tuple, list)) or len(rango_fechas) != 2:

    st.warning("Selecciona una fecha inicial y una fecha final.")

    st.stop()

fecha_inicio, fecha_fin = rango_fechas

if fecha_inicio > fecha_fin:

    st.error("La fecha inicial no puede ser posterior a la fecha final.")

    st.stop()

if (fecha_fin - fecha_inicio).days > 49:

    st.error("Selecciona un periodo máximo de 50 días.")

    st.stop()

# Obtener token
try:
    TOKEN = st.secrets["mi_token"]

except Exception:

    st.error(
        "No se encontró la API Key. "
        "Configura mi_token en .streamlit/secrets.toml."
    )

    st.stop()

# Consultar información
try:

    with st.spinner("Consultando información de NASA..."):

        df = obtener_asteroides(
            TOKEN,
            fecha_inicio,
            fecha_fin
        )

except requests.exceptions.RequestException as error:

    st.error(f"No fue posible consultar la API de NASA: {error}")

    st.stop()

except Exception as error:

    st.error(f"Ocurrió un error al procesar los datos: {error}")

    st.stop()

# Validar datos
if df.empty:

    st.warning("No se encontraron asteroides en el periodo seleccionado.")

    st.stop()

# Aplicar filtro de peligrosidad
if peligrosidad == "Potencialmente peligrosos":

    df_filtrado = df[
        df["potencialmente_peligroso"] == True
    ].copy()

elif peligrosidad == "No peligrosos":

    df_filtrado = df[
        df["potencialmente_peligroso"] == False
    ].copy()

else:

    df_filtrado = df.copy()

if df_filtrado.empty:

    st.warning("No hay registros para los filtros seleccionados.")

    st.stop()

# Indicadores principales
st.subheader("Indicadores generales")

col1, col2, col3 = st.columns(3)

total = len(df_filtrado)

peligrosos = df_filtrado[
    df_filtrado["potencialmente_peligroso"] == True
].shape[0]

velocidad_promedio = df_filtrado["velocidad_kmh"].mean()

col1.metric(
    "Asteroides registrados",
    f"{total:,}"
)

col2.metric(
    "Potencialmente peligrosos",
    f"{peligrosos:,}"
)

col3.metric(
    "Velocidad promedio",
    f"{velocidad_promedio:,.0f} km/h"
)

st.divider()

# Gráfica 1: distribución
st.subheader("1. ¿Cómo se distribuyen las velocidades de los asteroides?")

fig1 = px.histogram(
    df_filtrado,
    x="velocidad_kmh",
    nbins=25,
    title="Distribución de velocidades de acercamiento",
    labels={
        "velocidad_kmh": "Velocidad (km/h)",
        "count": "Número de asteroides"
    },
    color_discrete_sequence=[AZUL]
)

st.plotly_chart(fig1, use_container_width=True)

# Gráfica 2: comparación
st.subheader("2. ¿Cuántos asteroides se registran por semana?")

conteo_semanal = (
    df_filtrado.groupby(
        ["semana", "potencialmente_peligroso"]
    )
    .size()
    .reset_index(name="cantidad")
)

conteo_semanal["clasificacion"] = (
    conteo_semanal["potencialmente_peligroso"]
    .map({
        True: "Potencialmente peligrosos",
        False: "No peligrosos"
    })
)

fig2 = px.bar(
    conteo_semanal,
    x="semana",
    y="cantidad",
    color="clasificacion",
    barmode="group",
    title="Registros semanales según peligrosidad",
    labels={
        "semana": "Semana",
        "cantidad": "Número de asteroides",
        "clasificacion": "Clasificación"
    },
    color_discrete_sequence=COLORES
)

st.plotly_chart(fig2, use_container_width=True)

# Gráfica 3: relación
st.subheader("3. ¿Existe relación entre el diámetro y la velocidad?")

fig3 = px.scatter(
    df_filtrado,
    x="diametro_max_km",
    y="velocidad_kmh",
    color="potencialmente_peligroso",
    hover_name="nombre",
    title="Relación entre diámetro y velocidad",
    labels={
        "diametro_max_km": "Diámetro máximo (km)",
        "velocidad_kmh": "Velocidad (km/h)",
        "potencialmente_peligroso": "Potencialmente peligroso"
    },
    color_discrete_sequence=["#56B4E9", "#E69F00"]
)

st.plotly_chart(fig3, use_container_width=True)

# Gráfica 4: evolución
st.subheader("4. ¿Cómo evoluciona el registro diario de asteroides?")

conteo_diario = (
    df_filtrado.groupby("fecha")
    .size()
    .reset_index(name="cantidad")
)

fig4 = px.line(
    conteo_diario,
    x="fecha",
    y="cantidad",
    markers=True,
    title="Evolución diaria de registros",
    labels={
        "fecha": "Fecha",
        "cantidad": "Número de asteroides"
    }
)

fig4.update_traces(
    line=dict(color=AZUL, width=3)
)

st.plotly_chart(fig4, use_container_width=True)

# Tabla de datos
st.divider()

st.subheader("Datos consultados")

st.dataframe(
    df_filtrado.sort_values("fecha", ascending=False),
    use_container_width=True,
    hide_index=True
)

st.caption(
    "Fuente: NASA NeoWs. Datos obtenidos mediante su API pública. "
    "Las distancias y velocidades corresponden a los acercamientos registrados."
)
