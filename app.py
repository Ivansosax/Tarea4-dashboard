# -*- coding: utf-8 -*-
"""
Dashboard interactivo – Calidad del aire en Colombia (PM2.5, 2011–2025)
Tarea 4 – Programación para el análisis de datos (203008069) – UNAD
Estudiante: Ivan Leonardo Sosa Chinome – Grupo 50

El dashboard NO es un análisis nuevo: reutiliza la limpieza, los gráficos de la
Parte 3, la prueba t de Welch de la Parte 1 y las conclusiones de la Tarea 3.
"""
import unicodedata

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import streamlit as st
from scipy import stats

# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="Calidad del aire en Colombia – PM2.5",
    page_icon="🌫️",
    layout="wide",
)

RUTA_DATOS = "calidad_aire_colombia.csv"
LIMITE = 25  # Límite anual de PM2.5, Resolución 2254 de 2017 (µg/m³)
BINS = [0, 10, 15, 25, np.inf]
ETIQUETAS = ["Baja (≤10)", "Moderada (10-15)", "Alta (15-25)", "Supera norma (>25)"]
COLORES = ["#4CAF50", "#FFC107", "#FF9800", "#E53935"]  # verde -> rojo

sns.set_theme(style="whitegrid")


def num(x, d=2):
    """Formato colombiano: 1.292 y 16,42"""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ---------------------------------------------------------------------------
# Carga y limpieza (misma lógica de la Tarea 3, Parte 0 y Parte 1)
# ---------------------------------------------------------------------------
def normalizar(texto):
    """Mayúsculas y sin tildes: 'Bogotá, D.C.' -> 'BOGOTA, D.C.'"""
    texto = unicodedata.normalize("NFKD", str(texto).strip().upper())
    return "".join(c for c in texto if not unicodedata.combining(c))


@st.cache_data(show_spinner="Cargando y limpiando los datos...")
def cargar_datos(ruta):
    # thousands=',' -> el CSV escribe los miles con coma ('2,011')
    df = pd.read_csv(ruta, thousands=",")

    # Códigos como texto (son identificadores, no cantidades)
    df["ID Estacion"] = df["ID Estacion"].astype(str)
    df["Código del Departamento"] = df["Código del Departamento"].astype(str)
    df["Código del Municipio"] = df["Código del Municipio"].astype("Int64").astype(str)

    # 1. Nombres de departamento y municipio normalizados (49 -> 24 departamentos)
    for col in ["Nombre del Departamento", "Nombre del Municipio"]:
        df[col] = df[col].apply(normalizar)

    # 4. Eliminar filas duplicadas (45,5 % del archivo)
    df = df.drop_duplicates().reset_index(drop=True)

    # 5. Corregir departamentos mal asignados con el código DANE del municipio
    cod_mpio = pd.to_numeric(df["Código del Municipio"], errors="coerce")
    cod_depto_segun_mpio = cod_mpio // 1000
    cod_depto = pd.to_numeric(df["Código del Departamento"], errors="coerce")
    mal = cod_depto_segun_mpio.notna() & (cod_depto_segun_mpio != cod_depto)
    nombre_por_codigo = df.groupby("Código del Departamento")["Nombre del Departamento"].agg(
        lambda s: s.mode()[0]
    )
    df.loc[mal, "Código del Departamento"] = cod_depto_segun_mpio[mal].astype(int).astype(str)
    df.loc[mal, "Nombre del Departamento"] = df.loc[mal, "Código del Departamento"].map(nombre_por_codigo)

    # Subconjunto de análisis: PM2.5 con exposición de 24 horas
    pm25 = df[(df["Variable"] == "PM2.5") & (df["Tiempo de exposición (horas)"] == 24)].copy()

    # Categorización de la Parte 2 (OMS 2021 y Res. 2254/2017)
    pm25["Categoría PM2.5"] = pd.cut(pm25["Promedio"], bins=BINS, labels=ETIQUETAS)
    return pm25


try:
    pm25 = cargar_datos(RUTA_DATOS)
except FileNotFoundError:
    st.error(f"No se encontró el archivo de datos '{RUTA_DATOS}'. Debe estar en la misma carpeta que app.py.")
    st.stop()


@st.cache_data
def resumen_hallazgos(datos):
    """Cálculos fijos de la sección Hallazgos (todos los datos): se hacen una sola vez."""
    anual = datos.groupby("Año")["Promedio"].mean()
    años_est = datos.groupby("Estación")["Año"].nunique()
    continuas = años_est[años_est >= 12].index
    anual_cont = datos[datos["Estación"].isin(continuas)].groupby("Año")["Promedio"].mean()
    sobre = (datos[datos["Promedio"] > LIMITE]["Nombre del Departamento"]
             .value_counts().head(8).sort_values())
    return anual, anual_cont, sobre


FILTROS_INICIALES = {"f_deptos": [], "f_tipo": "Todas", "f_repr": 0}


def restablecer_filtros():
    for clave, valor in FILTROS_INICIALES.items():
        st.session_state[clave] = valor
    st.session_state["f_anios"] = (int(pm25["Año"].min()), int(pm25["Año"].max()))

# ---------------------------------------------------------------------------
# Sidebar – Filtros
# ---------------------------------------------------------------------------
with st.sidebar:
    st.header("🔎 Filtros")
    st.caption("Todo el tablero (tabla, cifras y gráficos) se actualiza con estos filtros.")

    deptos_disp = sorted(pm25["Nombre del Departamento"].unique())
    deptos = st.multiselect(
        "Departamentos",
        options=deptos_disp,
        default=[],
        placeholder="Todos los departamentos",
        help="Deje vacío para ver todo el país.",
        key="f_deptos",
    )

    tipo = st.selectbox(
        "Tipo de estación",
        options=["Todas", "Fija", "Indicativa"],
        help="Fija: mide todo el año en el mismo lugar. Indicativa: campañas temporales más cortas.",
        key="f_tipo",
    )

    anio_min, anio_max = int(pm25["Año"].min()), int(pm25["Año"].max())
    anios = st.slider("Periodo (años)", anio_min, anio_max, (anio_min, anio_max), key="f_anios")

    repr_min = st.slider(
        "Representatividad mínima del año medido (%)",
        0, 100, 0, step=5,
        help="Porcentaje del año en que la estación tuvo datos. "
             "75 % es el criterio usual para considerar válido un promedio anual.",
        key="f_repr",
    )

    st.button("↺ Restablecer filtros", on_click=restablecer_filtros, width="stretch")

    st.divider()
    st.caption(
        "Fuente: IDEAM – SISAIRE, datos.gov.co (descarga del 9-nov-2026). "
        "PM2.5, promedios anuales con exposición de 24 h."
    )

# Aplicar filtros
filtro = pm25["Año"].between(*anios)
if deptos:
    filtro &= pm25["Nombre del Departamento"].isin(deptos)
if tipo != "Todas":
    filtro &= pm25["Tipo de Estación"] == tipo
if repr_min > 0:
    filtro &= pm25["Representatividad Temporal"] >= repr_min
dff = pm25[filtro]

# ---------------------------------------------------------------------------
# Encabezado
# ---------------------------------------------------------------------------
st.title("🌫️ Calidad del aire en Colombia: material particulado fino PM2.5 (2011–2025)")
st.markdown(
    "Tablero basado en el análisis exploratorio de la Tarea 3 sobre el dataset "
    "**Calidad del Aire en Colombia (Promedio Anual)** del IDEAM. "
    "Se analizan los promedios anuales de **PM2.5**, las partículas más finas y dañinas "
    "para la salud, frente al límite legal de **25 µg/m³** (Resolución 2254 de 2017)."
)
st.caption("¿Qué es µg/m³? Microgramos por metro cúbico: cuántas partículas (medidas por su peso) "
           "hay en un metro cúbico de aire. Mientras más alto el número, más contaminado está el aire.")

if dff.empty:
    st.warning("No hay registros con esta combinación de filtros. Amplíe la selección en la barra lateral.")
    st.stop()

tab_exp, tab_vis, tab_est, tab_hall = st.tabs(
    ["📋 Exploración de datos", "📊 Visualizaciones", "🧪 Validación estadística", "💡 Hallazgos"]
)

# ---------------------------------------------------------------------------
# Sección 1 – Exploración de datos
# ---------------------------------------------------------------------------
with tab_exp:
    st.subheader("Exploración de datos")
    st.caption(f"Registros mostrados según los filtros: {num(len(dff), 0)} de {num(len(pm25), 0)}")

    pct_sobre = (dff["Promedio"] > LIMITE).mean() * 100
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Media PM2.5 (µg/m³)", num(dff['Promedio'].mean()),
              help="Concentración promedio anual de los registros filtrados.")
    c2.metric("Desviación estándar (µg/m³)", num(dff['Promedio'].std()) if len(dff) > 1 else "—",
              help="Qué tanto varían los valores alrededor de la media.")
    c3.metric("Registros", num(len(dff), 0),
              help="Cada registro es el promedio de una estación en un año.")
    c4.metric("Estaciones", num(dff['Estación'].nunique(), 0))
    c5.metric("Registros sobre la norma", f"{num(pct_sobre, 1)} %",
              help="Porcentaje de registros con promedio anual mayor a 25 µg/m³.")

    columnas = ["Año", "Nombre del Departamento", "Nombre del Municipio", "Estación",
                "Tipo de Estación", "Promedio", "Categoría PM2.5", "Mediana", "Percentil 98",
                "No. de datos", "Representatividad Temporal", "Porcentaje excedencias limite actual"]
    tabla = (dff[columnas]
             .rename(columns={"Nombre del Departamento": "Departamento",
                              "Nombre del Municipio": "Municipio",
                              "Promedio": "PM2.5 promedio (µg/m³)",
                              "No. de datos": "Días medidos",
                              "Representatividad Temporal": "Representatividad (%)",
                              "Porcentaje excedencias limite actual": "% días sobre límite diario"})
             .sort_values(["Año", "Departamento"]))
    st.dataframe(
        tabla, hide_index=True, width="stretch", height=380,
        column_config={
            "Año": st.column_config.NumberColumn(format="%d"),
            "PM2.5 promedio (µg/m³)": st.column_config.NumberColumn(format="%.1f"),
            "Mediana": st.column_config.NumberColumn(format="%.1f"),
            "Percentil 98": st.column_config.NumberColumn(format="%.1f"),
        },
    )
    st.download_button("⬇️ Descargar datos filtrados (CSV)",
                       tabla.to_csv(index=False).encode("utf-8"),
                       file_name="pm25_filtrado.csv", mime="text/csv")

# ---------------------------------------------------------------------------
# Sección 2 – Visualizaciones (gráficos de la Tarea 3, Parte 3)
# ---------------------------------------------------------------------------
with tab_vis:
    st.subheader("Visualizaciones")
    st.caption("Gráficos de la Tarea 3 (Parte 3), recalculados con los filtros activos. "
               "La línea roja marca el límite anual de 25 µg/m³.")

    col_a, col_b = st.columns(2)

    # 3.1 Barras: registros por departamento
    with col_a:
        st.markdown("**¿De dónde vienen los datos?** Registros por departamento")
        top = dff["Nombre del Departamento"].value_counts().head(10).sort_values()
        fig, ax = plt.subplots(figsize=(7, 5))
        top.plot(kind="barh", color="steelblue", ax=ax)
        ax.bar_label(ax.containers[0], padding=3)
        ax.set_title("Número de registros anuales de PM2.5 por departamento (10 principales)")
        ax.set_xlabel("Número de registros (estación-año)")
        ax.set_ylabel("Departamento")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    # 3.3 Torta: proporción por categoría
    with col_b:
        st.markdown("**¿Qué tan limpio es el aire?** Registros por nivel de concentración")
        prop = dff["Categoría PM2.5"].value_counts().reindex(ETIQUETAS, fill_value=0)
        prop = prop[prop > 0]
        fig, ax = plt.subplots(figsize=(7, 5))
        ax.pie(prop, labels=prop.index, autopct="%1.1f%%", startangle=90,
               colors=[COLORES[ETIQUETAS.index(e)] for e in prop.index],
               wedgeprops={"edgecolor": "white"})
        ax.set_title("Proporción de registros de PM2.5 por categoría de concentración")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    col_c, col_d = st.columns(2)

    # 3.2 Boxplot por tipo de estación
    with col_c:
        st.markdown("**¿Miden distinto las estaciones fijas y las indicativas?**")
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.boxplot(data=dff, x="Tipo de Estación", y="Promedio", hue="Tipo de Estación",
                    palette="Set2", legend=False, ax=ax,
                    order=sorted(dff["Tipo de Estación"].dropna().unique()))
        ax.axhline(LIMITE, color="red", linestyle="--", label="Límite anual Res. 2254/2017 (25 µg/m³)")
        ax.set_title("Distribución del promedio anual de PM2.5 según el tipo de estación")
        ax.set_xlabel("Tipo de estación")
        ax.set_ylabel("PM2.5 promedio anual (µg/m³)")
        ax.legend()
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    # 3.8 Dispersión combinada
    with col_d:
        st.markdown("**Concentración anual vs. días que superan el límite diario**")
        fig, ax = plt.subplots(figsize=(7, 5))
        sns.scatterplot(data=dff, x="Promedio", y="Porcentaje excedencias limite actual",
                        hue="Tipo de Estación", size="No. de datos", sizes=(10, 200),
                        palette="Set2", alpha=0.6, edgecolor="gray", ax=ax)
        ax.axvline(LIMITE, color="red", linestyle="--", label="Límite anual (25 µg/m³)")
        ax.set_title("Promedio anual vs. % de días sobre el límite diario\n"
                     "(color = tipo de estación, tamaño = días medidos)")
        ax.set_xlabel("PM2.5 promedio anual (µg/m³)")
        ax.set_ylabel("% de días sobre el límite diario")
        ax.legend(fontsize=7, loc="upper left")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    # 3.7 Tendencia temporal
    st.markdown("**¿Cómo ha cambiado el PM2.5 con los años?** "
                "Departamentos con más registros dentro de la selección")
    deptos_tend = dff["Nombre del Departamento"].value_counts().head(4).index
    serie = (dff[dff["Nombre del Departamento"].isin(deptos_tend)]
             .groupby(["Año", "Nombre del Departamento"])["Promedio"].mean().reset_index())
    general = dff.groupby("Año")["Promedio"].mean()
    fig, ax = plt.subplots(figsize=(12, 5))
    sns.lineplot(data=serie, x="Año", y="Promedio", hue="Nombre del Departamento", marker="o", ax=ax)
    ax.plot(general.index, general.values, color="black", linestyle="--", linewidth=2,
            label="Promedio de la selección")
    ax.axhline(LIMITE, color="red", linestyle=":", label="Límite anual Res. 2254/2017 (25 µg/m³)")
    ax.set_title("Evolución del promedio anual de PM2.5 (departamentos con más registros)")
    ax.set_xlabel("Año")
    ax.set_ylabel("PM2.5 promedio anual (µg/m³)")
    ax.set_xticks(sorted(dff["Año"].unique()))
    ax.legend(title="Departamento", bbox_to_anchor=(1.01, 1), loc="upper left")
    fig.tight_layout()
    st.pyplot(fig)
    plt.close(fig)

# ---------------------------------------------------------------------------
# Sección 3 – Validación estadística (prueba t de Welch, Tarea 3 Parte 1.6)
# ---------------------------------------------------------------------------
with tab_est:
    st.subheader("Validación estadística")
    st.markdown(
        "**Pregunta:** ¿las estaciones **fijas** y las **indicativas** registran niveles de PM2.5 "
        "realmente distintos, o la diferencia podría ser casualidad?"
    )

    st.info(
        "**Resultado de la Tarea 3 (todos los datos, 1.292 registros).** "
        "Las estaciones fijas registran en promedio **16,42 µg/m³** y las indicativas **14,55 µg/m³**: "
        "una diferencia de **1,87 µg/m³**. Si en realidad no hubiera diferencia entre ellas, sería muy raro "
        "(menos de 1 probabilidad en 100) encontrar una brecha así; por eso se concluye que la diferencia "
        "**es real**. Pero también es **pequeña**: equivale a menos del 8 % del límite legal y se explica "
        "más por *dónde* están las estaciones (las fijas, en ciudades con tráfico e industria) que por el "
        "tipo de equipo."
    )
    st.caption("Detalle técnico: prueba t de Welch para muestras independientes, t = 2,61, p = 0,0097, α = 0,05.")

    st.markdown("#### La misma prueba con los filtros activos")
    if tipo != "Todas":
        st.warning("Para comparar los dos tipos de estación, seleccione **Tipo de estación = Todas** en la barra lateral.")
    else:
        fija = dff.loc[dff["Tipo de Estación"] == "Fija", "Promedio"]
        indic = dff.loc[dff["Tipo de Estación"] == "Indicativa", "Promedio"]
        if len(fija) < 2 or len(indic) < 2:
            st.warning("Con estos filtros no hay suficientes registros de ambos tipos de estación "
                       "(se necesitan al menos 2 de cada uno).")
        else:
            t_stat, p_val = stats.ttest_ind(fija, indic, equal_var=False)
            dif = fija.mean() - indic.mean()
            k1, k2, k3 = st.columns(3)
            k1.metric("Media estaciones fijas (µg/m³)", num(fija.mean()), help=f"{len(fija)} registros")
            k2.metric("Media estaciones indicativas (µg/m³)", num(indic.mean()), help=f"{len(indic)} registros")
            k3.metric("Diferencia fija − indicativa (µg/m³)", ("+" if dif > 0 else "−") + num(abs(dif)))

            mayor = "fijas" if dif > 0 else "indicativas"
            if p_val < 0.05:
                texto = (f"✅ **La diferencia parece real.** En la selección actual, las estaciones {mayor} "
                         f"registran en promedio {num(abs(dif))} µg/m³ más. Si los dos tipos de estación midieran "
                         f"lo mismo, sería poco probable (menos de 5 en 100) ver una diferencia así por azar.")
                if abs(dif) < 5:
                    texto += (" Aun así, es una diferencia **pequeña** frente al límite de 25 µg/m³, "
                              "así que en la práctica no cambia las conclusiones sobre la calidad del aire.")
                st.success(texto)
            else:
                st.info(f"➖ **No hay evidencia suficiente de una diferencia.** En la selección actual la brecha "
                        f"es de {num(abs(dif))} µg/m³ a favor de las {mayor}, pero podría deberse al azar o a "
                        f"que hay pocos registros. Los dos tipos de estación se comportan de forma parecida.")
            st.caption(f"Detalle técnico: t de Welch = {num(t_stat)}, p = {num(p_val, 4)}, "
                       f"n fijas = {len(fija)}, n indicativas = {len(indic)}.")

    with st.expander("¿Por qué importa esta comparación?"):
        st.markdown(
            "- Las estaciones **indicativas** miden por periodos cortos (a veces un solo mes), así que sus "
            "promedios son menos estables.\n"
            "- Saber que la diferencia es pequeña permite **usar ambos tipos de estación** para describir la "
            "calidad del aire, siempre que se revise cuántos días midió cada una.\n"
            "- Una diferencia \"estadísticamente real\" no siempre es **importante**: con muchos datos, "
            "hasta las diferencias pequeñas se detectan."
        )

# ---------------------------------------------------------------------------
# Sección 4 – Hallazgos (narrativa para audiencia no técnica)
# Usa todos los datos para que las conclusiones coincidan con la Tarea 3.
# ---------------------------------------------------------------------------
with tab_hall:
    st.subheader("Hallazgos: lo que cuentan los datos")
    st.caption("Esta sección resume las conclusiones de la Tarea 3 y usa **todos los datos**, "
               "sin importar los filtros de la barra lateral.")

    st.markdown("### ¿Qué analicé?")
    st.markdown(
        "Revisé los registros oficiales del IDEAM sobre la calidad del aire en Colombia entre 2011 y 2025. "
        "Me concentré en el **PM2.5**: partículas tan pequeñas que entran hasta lo más profundo de los "
        "pulmones y se asocian con enfermedades del corazón y del sistema respiratorio. Cada dato es el "
        "promedio de un año en una estación de medición. Después de limpiar el archivo (casi la mitad de "
        "sus filas estaban repetidas) quedaron **1.292 promedios anuales de 393 estaciones en 21 departamentos**, "
        "que comparé con el límite legal colombiano de 25 µg/m³."
    )

    st.markdown("### ¿Qué encontré?")
    st.markdown(
        "1. **El aire de las zonas monitoreadas ha mejorado.** El nivel promedio de PM2.5 bajó de unos "
        "22 µg/m³ entre 2012 y 2016 a 12 µg/m³ en 2025. La mejora también aparece en las 15 estaciones que "
        "midieron casi todos los años (de 26,7 a 14,2 µg/m³), así que no se debe solo a que se instalaron "
        "estaciones nuevas en lugares más limpios.\n"
        "2. **Casi todos los registros cumplen la norma, pero el problema se concentra en pocos lugares.** "
        "9 de cada 10 promedios anuales están por debajo del límite. De los que lo superan, 7 de cada 10 "
        "están en **Antioquia (sobre todo el Valle de Aburrá) y Bogotá**.\n"
        "3. **Cuando el promedio anual de una estación es más alto, también suele tener más días con aire "
        "malo.** Casi no hay días por encima del límite diario cuando el promedio anual está por debajo "
        "de 20 µg/m³, pero esos días aumentan rápido cuando se acerca a 25. Esto describe que las dos cosas "
        "van juntas; no prueba que una cause la otra.\n"
        "4. **Las estaciones fijas marcan un poco más que las temporales**, pero la diferencia es pequeña "
        "(menos de 2 µg/m³) y se explica por su ubicación en ciudades con tráfico e industria."
    )

    g1, g2 = st.columns(2)
    with g1:
        anual, anual_cont, sobre = resumen_hallazgos(pm25)
        fig, ax = plt.subplots(figsize=(7, 4.5))
        ax.plot(anual.index, anual.values, marker="o", label="Todas las estaciones")
        ax.plot(anual_cont.index, anual_cont.values, marker="s",
                label="Estaciones que midieron casi todos los años")
        ax.axhline(LIMITE, color="red", linestyle=":", label="Límite legal (25)")
        ax.set_ylim(0, 30)
        ax.set_title("La contaminación por partículas finas viene bajando")
        ax.set_xlabel("Año")
        ax.set_ylabel("Nivel promedio de partículas finas")
        ax.legend(fontsize=8, loc="lower left")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)
    with g2:
        fig, ax = plt.subplots(figsize=(7, 4.5))
        colores_barras = ["#E53935" if d in ("ANTIOQUIA", "BOGOTA, D.C.") else "#9E9E9E" for d in sobre.index]
        sobre.plot(kind="barh", color=colores_barras, ax=ax)
        ax.bar_label(ax.containers[0], padding=3)
        ax.set_title("¿Dónde se pasó el límite legal? (años con aire por encima de la norma)")
        ax.set_xlabel("Número de casos (una estación en un año)")
        ax.set_ylabel("")
        fig.tight_layout()
        st.pyplot(fig)
        plt.close(fig)

    st.markdown("### ¿Qué significa?")
    st.markdown(
        "- Las medidas de control de las ciudades **probablemente están funcionando**, aunque estos datos "
        "por sí solos no permiten saber cuál medida explica la mejora.\n"
        "- Cumplir la norma colombiana **no equivale a aire sano**: solo 1 de cada 7 registros alcanza el "
        "nivel bajo que recomienda la Organización Mundial de la Salud.\n"
        "- Los esfuerzos deben enfocarse donde está el problema: **los corredores de tráfico del Valle de "
        "Aburrá y de Bogotá**.\n"
        "- Hay **regiones casi sin medición** (Amazonía, Orinoquía y Pacífico), por lo que estos resultados "
        "describen las zonas monitoreadas, no todo el país."
    )

    st.markdown("### ¿Qué se recomendaría?")
    st.markdown(
        "1. **Mantener y reforzar** las medidas en el Valle de Aburrá y Bogotá, revisando cada año las "
        "estaciones que siguen por encima del límite.\n"
        "2. **Ampliar la red de medición** hacia las regiones sin datos, para conocer la situación real "
        "de todo el país.\n"
        "3. **Exigir mediciones completas**: varios promedios altos vienen de campañas de un mes. Las "
        "decisiones deberían basarse en estaciones que midan al menos el 75 % del año.\n"
        "4. **Fijar una meta más cercana a la de la OMS**, porque la norma actual permite niveles que "
        "siguen afectando la salud.\n"
        "5. **Depurar la base oficial**: tenía filas repetidas, valores imposibles y estaciones ubicadas "
        "en el departamento equivocado."
    )

    st.divider()
    st.caption("Autor: Ivan Leonardo Sosa Chinome · Programación para el análisis de datos (203008069), "
               "grupo 50 · Universidad Nacional Abierta y a Distancia – UNAD · Diciembre de 2026")
