
import requests
import pandas as pd
import tomllib
from datetime import date, timedelta

# Leer la API Key
with open(".streamlit/secrets.toml", "rb") as archivo:
    secretos = tomllib.load(archivo)

TOKEN = secretos["mi_token"]

URL = "https://api.nasa.gov/neo/rest/v1/feed"

# Consultar los últimos 50 días completos
fecha_final = date(2026, 12, 7)
fecha_inicial = fecha_final - timedelta(days=49)

registros = []
inicio = fecha_inicial

# Dividir la consulta en periodos de máximo 7 días
while inicio <= fecha_final:
    fin = min(inicio + timedelta(days=6), fecha_final)

    parametros = {
        "start_date": inicio.isoformat(),
        "end_date": fin.isoformat(),
        "api_key": TOKEN
    }

    respuesta = requests.get(URL, params=parametros, timeout=30)

    print(f"Consultando del {inicio} al {fin}")
    print("Código de respuesta:", respuesta.status_code)

    if respuesta.status_code != 200:
        print("Error de NASA:", respuesta.text)
        break

    datos = respuesta.json()
    asteroides = datos.get("near_earth_objects", {})

    for fecha, objetos in asteroides.items():
        for objeto in objetos:
            acercamientos = objeto.get("close_approach_data", [])

            if not acercamientos:
                continue

            acercamiento = acercamientos[0]
            diametro = objeto.get("estimated_diameter", {}).get("kilometers", {})

            registros.append({
                "nombre": objeto.get("name"),
                "fecha": fecha,
                "diametro_min_km": diametro.get("estimated_diameter_min"),
                "diametro_max_km": diametro.get("estimated_diameter_max"),
                "velocidad_kmh": float(
                    acercamiento.get("relative_velocity", {}).get(
                        "kilometers_per_hour", 0
                    )
                ),
                "distancia_km": float(
                    acercamiento.get("miss_distance", {}).get(
                        "kilometers", 0
                    )
                ),
                "potencialmente_peligroso": objeto.get(
                    "is_potentially_hazardous_asteroid"
                )
            })

    inicio = fin + timedelta(days=1)

# Crear el DataFrame
df = pd.DataFrame(registros)

if not df.empty:
    df["fecha"] = pd.to_datetime(df["fecha"])

    # Eliminar registros duplicados
    df = df.drop_duplicates(subset=["nombre", "fecha"])

    # Crear categorías por semana
    df["semana"] = df["fecha"].dt.to_period("W").astype(str)

    print("\nTotal de registros:", len(df))
    print("Columnas:", df.columns.tolist())
    print("Semanas:", df["semana"].nunique())
    print("\nPrimeros registros:")
    print(df.head())

    # Verificar requisitos
    if len(df) >= 200 and 3 <= df["semana"].nunique() <= 12:
        df.to_csv("asteroides.csv", index=False, encoding="utf-8")
        print("\n¡Datos suficientes! Archivo asteroides.csv creado.")
    else:
        print("\nLos datos no cumplen todavía con los requisitos.")
        print("Se necesitan al menos 200 registros y entre 3 y 12 semanas.")
else:
    print("\nNo se obtuvieron registros.")
