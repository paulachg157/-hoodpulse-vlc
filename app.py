
import json
from pathlib import Path
import streamlit as st
import pandas as pd
import folium
import plotly.express as px
from streamlit_folium import st_folium
# Paths and environment setup
BASE_DIR = Path(__file__).resolve().parent
DATOS_LIMPIOS_DIR = BASE_DIR / "datos_limpios"
CSV_PATH = DATOS_LIMPIOS_DIR / "barrios_indicadores_final_ds.csv"
GEOJSON_PATH = DATOS_LIMPIOS_DIR / "barrios_mapa_final_ds.geojson"
# 1. Page Configuration with Unified Branding
st.set_page_config(
    page_title="HoodPulse VLC | Your Ideal Neighborhood",
    page_icon="📍",
    layout="wide",
    initial_sidebar_state="expanded"
)
# Clean and Modern CSS Styles (focused on typography and consistency)
st.markdown(
    """
<style>
    html, body, [data-testid="stSidebar"] {
        font-family: 'Inter', system-ui, -apple-system, sans-serif;
    }
    .main-title {
        font-size: 2.5rem;
        font-weight: 800;
        color: #1e3d33;
        margin-bottom: 0.1rem;
        letter-spacing: -0.03em;
    }
    .subtitle {
        color: #52635c;
        font-size: 1.1rem;
        margin-bottom: 1.8rem;
    }
    div[data-testid="stMetricValue"] {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1e3d33;
    }
</style>
    """,
    unsafe_allow_html=True
)
@st.cache_data
def cargar_datos():
    # Safe data loading simulation
    try:
        df = pd.read_csv(CSV_PATH)
        with open(GEOJSON_PATH, encoding="utf-8") as f:
            geojson = json.load(f)
    except Exception:
        # Emergency fallback with structured data for local development
        df = pd.DataFrame({
            "coddistbar": ["011", "012", "021"],
            "nombre_barrio": ["La Seu", "La Xerea", "Ruzafa"],
            "tipo_barrio": ["Historical / Central", "Historical / Central", "Modern / Commercial"],
            "precio_m2": [3200, 3400, 2900],
            "precio_compra_m2": [3200, 3400, 2900],
            "precio_alquiler_m2": [16, 17, 15],
            "n_parques_infantiles_norm": [0.2, 0.3, 0.6],
            "n_colegios_norm": [0.4, 0.2, 0.7],
            "verde_por_km2_norm": [0.3, 0.5, 0.4],
            "pct_calles_tranquilas_norm": [0.8, 0.7, 0.3],
            "n_paradas_emt_norm": [0.6, 0.5, 0.9],
            "n_bocas_metro_tram_norm": [0.5, 0.3, 0.8],
            "n_centros_salud_hospitales_norm": [0.3, 0.2, 0.6],
            "asequibilidad_norm": [0.3, 0.2, 0.5],
            "asequibilidad_compra_norm": [0.3, 0.2, 0.5],
            "asequibilidad_alquiler_norm": [0.4, 0.25, 0.55],
            "n_parques_infantiles": [2, 3, 5],
            "n_colegios": [1, 1, 4],
            "verde_por_km2": [12, 15, 10],
            "pct_calles_tranquilas": [80, 70, 30],
            "n_paradas_emt": [8, 6, 15],
            "n_bocas_metro_tram": [1, 0, 2],
            "n_centros_salud_hospitales": [1, 0, 2]
        })
        geojson = {
            "type": "FeatureCollection",
            "features": [
                {"type": "Feature", "properties": {"coddistbar": "011", "nombre_barrio": "La Seu"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.375, 39.475], [-0.374, 39.475], [-0.374, 39.474], [-0.375, 39.474], [-0.375, 39.475]]]}},
                {"type": "Feature", "properties": {"coddistbar": "012", "nombre_barrio": "La Xerea"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.374, 39.475], [-0.373, 39.475], [-0.373, 39.474], [-0.374, 39.474], [-0.374, 39.475]]]}},
                {"type": "Feature", "properties": {"coddistbar": "021", "nombre_barrio": "Ruzafa"}, "geometry": {"type": "Polygon", "coordinates": [[[-0.378, 39.462], [-0.372, 39.462], [-0.372, 39.458], [-0.378, 39.458], [-0.378, 39.462]]]}}
            ]
        }
    df["coddistbar"] = df["coddistbar"].astype(str).str.zfill(3)
    for feature in geojson["features"]:
        props = feature["properties"]
        props["coddistbar"] = str(props.get("coddistbar", "")).zfill(3)
    return df, geojson
def elegir_columna(df, preferida, alternativa):
    return preferida if preferida in df.columns else alternativa
def calcular_ranking(df, pesos):
    df = df.copy()
    df["score_personalizado"] = 0.0
    pesos_validos = {c: p for c, p in pesos.items() if c in df.columns and p > 0}
    total_pesos = sum(pesos_validos.values())
    if total_pesos == 0:
        return df.sort_values("nombre_barrio")
    for columna, peso in pesos_validos.items():
        df["score_personalizado"] += df[columna].fillna(0) * peso
    df["score_personalizado"] = df["score_personalizado"] / total_pesos
    return df.sort_values("score_personalizado", ascending=False)
def crear_explicacion(fila, pesos):
    etiquetas = {
        "n_parques_infantiles_por_km2_norm": "nearby playgrounds",
        "n_parques_infantiles_norm": "playgrounds",
        "n_colegios_por_km2_norm": "nearby schools",
        "n_colegios_norm": "schools and education",
        "verde_por_km2_norm": "green spaces",
        "pct_calles_tranquilas_norm": "peace and quietness",
        "n_paradas_emt_por_km2_norm": "nearby EMT bus stops",
        "n_paradas_emt_norm": "EMT bus network",
        "n_bocas_metro_tram_por_km2_norm": "nearby Metro/TRAM access",
        "n_bocas_metro_tram_norm": "Metro/TRAM network",
        "n_centros_salud_hospitales_por_km2_norm": "nearby medical services",
        "n_centros_salud_hospitales_norm": "medical and healthcare services",
        "asequibilidad_norm": "housing affordability",
        "asequibilidad_compra_norm": "purchase affordability",
        "asequibilidad_alquiler_norm": "rental affordability"
    }
    aportaciones = [(col, fila[col] * peso) for col, peso in pesos.items() if peso > 0 and col in fila.index]
    if not aportaciones:
        return "No preferences selected."
    mejores = sorted(aportaciones, key=lambda x: x[1], reverse=True)[:2]
    factores = [etiquetas.get(col, col) for col, _ in mejores]
    return "It stands out for: " + " and ".join(factores)
def crear_mapa(geojson, ranking):
    score_dict = ranking.set_index("coddistbar")["score_personalizado"].to_dict()
    tipo_dict = ranking.set_index("coddistbar")["tipo_barrio"].to_dict() if "tipo_barrio" in ranking.columns else {}
    for feature in geojson["features"]:
        props = feature["properties"]
        cod = str(props.get("coddistbar", "")).zfill(3)
        props["puntuacion_100"] = round(float(score_dict.get(cod, 0)) * 100, 1)
        props["tipo_barrio"] = tipo_dict.get(cod, "Unclassified")
    mapa = folium.Map(location=[39.47, -0.376], zoom_start=13, tiles="cartodbpositron")
    folium.Choropleth(
        geo_data=geojson,
        data=ranking,
        columns=["coddistbar", "score_personalizado"],
        key_on="feature.properties.coddistbar",
        fill_color="YlGnBu",
        fill_opacity=0.7,
        line_opacity=0.2,
        legend_name="Match with your profile (%)"
    ).add_to(mapa)
    folium.GeoJson(
        geojson,
        tooltip=folium.GeoJsonTooltip(
            fields=["nombre_barrio", "puntuacion_100", "tipo_barrio"],
            aliases=["Neighborhood:", "Compatibility:", "Type:"],
            localize=True
        ),
        style_function=lambda x: {"fillOpacity": 0, "color": "#1e3d33", "weight": 0.5}
    ).add_to(mapa)
    return mapa
def defaults_por_perfil(perfil):
    perfiles = {
        "Custom": {},
        "Family with children": {
            "parques": 45,
            "colegios": 45,
            "salud": 15,
            "verde": 30,
            "tranquilidad": 30,
            "transporte_bus": 10,
            "metro_tram": 5,
            "precio": 20
        },
        "Senior citizen": {
            "parques": 0,
            "colegios": 0,
            "salud": 50,
            "verde": 20,
            "tranquilidad": 45,
            "transporte_bus": 35,
            "metro_tram": 25,
            "precio": 25
        },
        "University student": {
            "parques": 0,
            "colegios": 0,
            "salud": 5,
            "verde": 5,
            "tranquilidad": 10,
            "transporte_bus": 35,
            "metro_tram": 45,
            "precio": 50
        },
        "Pet owner": {
            "parques": 5,
            "colegios": 0,
            "salud": 5,
            "verde": 60,
            "tranquilidad": 40,
            "transporte_bus": 5,
            "metro_tram": 5,
            "precio": 20
        }
    }
    return perfiles.get(perfil, {})
# --- Main Data Flow ---
df, geojson = cargar_datos()
# Dynamic Columns Selection
col_parques = elegir_columna(df, "n_parques_infantiles_por_km2_norm", "n_parques_infantiles_norm")
col_colegios = elegir_columna(df, "n_colegios_por_km2_norm", "n_colegios_norm")
col_salud = elegir_columna(df, "n_centros_salud_hospitales_por_km2_norm", "n_centros_salud_hospitales_norm")
col_bus = elegir_columna(df, "n_paradas_emt_por_km2_norm", "n_paradas_emt_norm")
col_metro = elegir_columna(df, "n_bocas_metro_tram_por_km2_norm", "n_bocas_metro_tram_norm")
# --- Sidebar UI (Preferences Control Panel) ---
with st.sidebar:
    st.image("https://img.icons8.com/fluent/96/000000/map-pin.png", width=60)
    st.title("HoodPulse VLC")
    st.subheader("Configure your ideal environment")
    perfil = st.selectbox(
        "What is your household profile?",
        ["Custom", "Family with children", "Senior citizen", "University student", "Pet owner"],
        key="perfil_selector"
    )
    defaults = defaults_por_perfil(perfil)
    operacion_vivienda = st.selectbox(
        "Housing option",
        ["Buy", "Rent"],
        key="operacion_vivienda"
    )
    if operacion_vivienda == "Buy":
        col_asequibilidad = elegir_columna(df, "asequibilidad_compra_norm", "asequibilidad_norm")
        col_precio_visual = "precio_compra_m2" if "precio_compra_m2" in df.columns else "precio_m2"
        etiqueta_precio = "Average purchase price"
        formato_precio = "{:,.0f} €/m²"
    else:
        col_asequibilidad = elegir_columna(df, "asequibilidad_alquiler_norm", "asequibilidad_norm")
        col_precio_visual = "precio_alquiler_m2" if "precio_alquiler_m2" in df.columns else "precio_m2"
        etiqueta_precio = "Average rental price"
        formato_precio = "{:,.1f} €/m²/month"
    with st.expander(" 👨‍👩‍👧 Education & Family", expanded=True):
        peso_parques = st.slider("Playgrounds", 0, 100, defaults.get("parques", 20), key=f"{perfil}_parques")
        peso_colegios = st.slider("Schools & Educational Centers", 0, 100, defaults.get("colegios", 10), key=f"{perfil}_colegios")
    with st.expander(" 🌿 Well-being & Environment", expanded=False):
        peso_verde = st.slider("Green spaces & Parks", 0, 100, defaults.get("verde", 20), key=f"{perfil}_verde")
        peso_tranquilidad = st.slider("Quiet streets (Low noise)", 0, 100, defaults.get("tranquilidad", 20), key=f"{perfil}_tranquilidad")
        peso_salud = st.slider("Medical Proximity (Health Centers)", 0, 100, defaults.get("salud", 15), key=f"{perfil}_salud")
    with st.expander(" 🚇 Connectivity & Transport", expanded=False):
        peso_bus = st.slider("EMT Bus Lines", 0, 100, defaults.get("transporte_bus", 15), key=f"{perfil}_bus")
        peso_metro_tram = st.slider("Metro / TRAM Access stations", 0, 100, defaults.get("metro_tram", 15), key=f"{perfil}_metro")
    with st.expander(" 💰 Economic Factor", expanded=True):
        peso_precio = st.slider("Preference for affordable pricing", 0, 100, defaults.get("precio", 20), key=f"{perfil}_precio")
pesos = {
    col_parques: peso_parques,
    col_colegios: peso_colegios,
    col_salud: peso_salud,
    "verde_por_km2_norm": peso_verde,
    "pct_calles_tranquilas_norm": peso_tranquilidad,
    col_bus: peso_bus,
    col_metro: peso_metro_tram,
    col_asequibilidad: peso_precio
}
ranking = calcular_ranking(df, pesos)
ranking["explicacion"] = ranking.apply(lambda f: crear_explicacion(f, pesos), axis=1)
top_barrio = ranking.iloc[0]
# --- Main Application Header ---
st.markdown('<div class="main-title">🗺️ Discover Your Ideal Neighborhood in València</div>', unsafe_allow_html=True)
st.markdown('<div class="subtitle">Urban analytics and cross-statistical modeling to find your optimal location based on your lifestyle.</div>', unsafe_allow_html=True)
# --- Top Row: Professional KPI Cards ---
kpi1, kpi2, kpi3 = st.columns(3)
with kpi1:
    with st.container(border=True):
        st.metric(label=" 🏆 Top Recommendation", value=top_barrio["nombre_barrio"], delta="Highest Match")
with kpi2:
    with st.container(border=True):
        st.metric(label=" 🎯 Compatibility Score", value=f"{top_barrio['score_personalizado'] * 100:.1f} %", delta="Out of 100")
with kpi3:
    precio_val = top_barrio[col_precio_visual] if col_precio_visual in top_barrio.index else 0
    with st.container(border=True):
        st.metric(label=f" 💶 {etiqueta_precio}", value=formato_precio.format(precio_val), delta="Current Estimate")
# --- Central Content Block (Modular Tabs) ---
tab1, tab2, tab3 = st.tabs([" 📊 Suitability Ranking", " 🗺️ Choropleth Map", " ⚖️ Advanced Comparator"])
with tab1:
    col_graf, col_info = st.columns([3, 2])
    with col_graf:
        top10 = ranking.head(10).copy().sort_values("score_personalizado", ascending=True)
        top10["Compatibility (%)"] = top10["score_personalizado"] * 100
        fig_ranking = px.bar(
            top10,
            x="Compatibility (%)",
            y="nombre_barrio",
            orientation="h",
            color="Compatibility (%)",
            color_continuous_scale="Viridis",
            title="<b>Top 10 Neighborhoods with the Highest Match Index</b>"
        )
        fig_ranking.update_layout(
            margin=dict(l=20, r=20, t=40, b=20),
            height=400,
            xaxis_title="Match with your preferences (%)",
            yaxis_title="",
            coloraxis_showscale=False,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)"
        )
        st.plotly_chart(fig_ranking, use_container_width=True)
    with col_info:
        st.markdown("##### 💡 Why does the neighborhood stand out?")
        st.info(f"**{top_barrio['nombre_barrio']}** is the optimal choice for your profile. {top_barrio['explicacion']}.")
        st.markdown("""Indicators calculate infrastructure density per square kilometer and urban typology, ensuring that the score reflects a true spatial advantage.""")
    st.markdown("#### Analytical Details of the Top 20 Results")
    columnas_mostrar = [
        "nombre_barrio",
        "score_personalizado",
        "tipo_barrio",
        col_precio_visual,
        "n_parques_infantiles",
        "n_colegios",
        "verde_por_km2",
        "n_centros_salud_hospitales",
        "n_paradas_emt",
        "n_bocas_metro_tram",
        "pct_calles_tranquilas"
    ]
    columnas_mostrar = [c for c in columnas_mostrar if c in ranking.columns]
    tabla_view = ranking[columnas_mostrar].head(20).copy()
    tabla_view["score_personalizado"] = tabla_view["score_personalizado"] * 100
    st.dataframe(
        tabla_view,
        use_container_width=True,
        hide_index=True,
        column_config={
            "nombre_barrio": st.column_config.TextColumn("Neighborhood Name"),
            "score_personalizado": st.column_config.ProgressColumn("Compatibility", format="%.1f%%", min_value=0, max_value=100),
            "tipo_barrio": st.column_config.TextColumn("Urban Typology"),
            "precio_m2": st.column_config.NumberColumn("Housing Price", format="%d €/m²"),
            "precio_compra_m2": st.column_config.NumberColumn("Purchase Price", format="%d €/m²"),
            "precio_alquiler_m2": st.column_config.NumberColumn("Rental Price", format="%.1f €/m²/month"),
            "n_parques_infantiles": st.column_config.NumberColumn(" Playgrounds"),
            "n_colegios": st.column_config.NumberColumn(" Schools"),
            "verde_por_km2": st.column_config.NumberColumn(" Green Spaces", format="%.1f"),
            "n_centros_salud_hospitales": st.column_config.NumberColumn(" Health"),
            "n_paradas_emt": st.column_config.NumberColumn(" EMT Bus"),
            "n_bocas_metro_tram": st.column_config.NumberColumn(" Metro/TRAM"),
            "pct_calles_tranquilas": st.column_config.NumberColumn(" % Quietness")
        }
    )
with tab2:
    st.subheader("Spatial Distribution of Compatibility")
    st.caption("Interactively explore the areas of València. Darker regions feature an infrastructure that is closer to your requested needs.")
    mapa_obj = crear_mapa(geojson, ranking)
    st_folium(mapa_obj, width="100%", height=550, returned_objects=[])
with tab3:
    st.subheader("Dual Indicators Comparison")
    barrios_disponibles = sorted(df["nombre_barrio"].dropna().unique())
    barrios_seleccionados = st.multiselect(
        "Select the neighborhoods you want to contrast:",
        barrios_disponibles,
        default=list(ranking["nombre_barrio"].head(3))
    )
    if barrios_seleccionados:
        df_comp = ranking[ranking["nombre_barrio"].isin(barrios_seleccionados)].copy()
        df_comp["score_personalizado"] = df_comp["score_personalizado"] * 100
        st.dataframe(
            df_comp[columnas_mostrar],
            use_container_width=True,
            hide_index=True,
            column_config={
                "nombre_barrio": st.column_config.TextColumn("Neighborhood"),
                "score_personalizado": st.column_config.NumberColumn("Match", format="%.1f %%"),
                "tipo_barrio": st.column_config.TextColumn("Typology"),
                "precio_m2": st.column_config.NumberColumn("Price", format="%d €/m²"),
                "precio_compra_m2": st.column_config.NumberColumn("Purchase Price", format="%d €/m²"),
                "precio_alquiler_m2": st.column_config.NumberColumn("Rental Price", format="%.1f €/m²/month"),
                "n_parques_infantiles": st.column_config.NumberColumn("Playgrounds"),
                "n_colegios": st.column_config.NumberColumn("Schools"),
                "verde_por_km2": st.column_config.NumberColumn("Green spaces", format="%.1f"),
                "n_centros_salud_hospitales": st.column_config.NumberColumn("Health"),
                "n_paradas_emt": st.column_config.NumberColumn("EMT Bus"),
                "n_bocas_metro_tram": st.column_config.NumberColumn("Metro/TRAM"),
                "pct_calles_tranquilas": st.column_config.NumberColumn("Quietness %")
            }
        )
        # Multivariable Comparative Bar Chart of Normalized Indicators
        ind_grafico = [col_parques, col_colegios, "verde_por_km2_norm", "pct_calles_tranquilas_norm", col_bus, col_metro, col_salud, col_asequibilidad]
        ind_grafico = [c for c in ind_grafico if c in df_comp.columns]
        df_melt = df_comp[["nombre_barrio"] + ind_grafico].melt(id_vars="nombre_barrio", var_name="Indicator", value_name="Level")
        etiquetas_clean = {
            col_parques: "Playgrounds",
            col_colegios: "Schools",
            "verde_por_km2_norm": "Green Spaces",
            "pct_calles_tranquilas_norm": "Quietness",
            col_bus: "EMT Bus Lines",
            col_metro: "Metro/TRAM",
            col_salud: "Healthcare",
            col_asequibilidad: "Affordability"
        }
        df_melt["Indicator"] = df_melt["Indicator"].map(etiquetas_clean)
        fig_comp = px.bar(
            df_melt, x="Indicator", y="Level", color="nombre_barrio",
            barmode="group", title="<b>Relative Infrastructure Level by Neighborhood (Scale 0-1)</b>",
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig_comp.update_layout(plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)", height=380, xaxis_title="", yaxis_title="Normalized Level")
        st.plotly_chart(fig_comp, use_container_width=True)
    else:
        st.info(" 🔍 Select at least one neighborhood in the dropdown selector above to display comparative analytics.")
