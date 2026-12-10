# 🌫️ Calidad del aire en Colombia: PM2.5 (2011–2025). Dashboard interactivo

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://tarea4-dashboard-w3uwnjfaizgx9fau3q8xq2.streamlit.app/)

## Descripción del proyecto

Este proyecto presenta, en un dashboard interactivo hecho con **Streamlit**, los resultados del análisis exploratorio de datos (EDA) que desarrollé en la Tarea 3 del curso *Programación para el análisis de datos*. El dashboard no es un análisis nuevo. Muestra los mismos datos, la misma limpieza, los mismos gráficos y las mismas conclusiones de la Tarea 3, pensados ahora para tomadores de decisiones y personas que no trabajan con datos.

Se usó el dataset **Calidad del Aire en Colombia (Promedio Anual)** del IDEAM, publicado en [datos.gov.co](https://www.datos.gov.co/Ambiente-y-Desarrollo-Sostenible/Calidad-Del-Aire-En-Colombia-Promedio-Anual-/kekd-7v7h) y alimentado por el SISAIRE. Es una fuente oficial, pública y georreferenciada que cubre 15 años de mediciones de cientos de estaciones del país. El análisis se concentra en el **material particulado fino PM2.5**, el contaminante que más afecta la salud cardiorrespiratoria, y lo compara con el límite anual de **25 µg/m³** de la Resolución 2254 de 2017.

Antes del análisis los datos se limpiaron: se leyeron los miles escritos con coma, se normalizaron los nombres de departamentos y municipios (de 49 a 24 departamentos), se eliminaron 13.938 filas duplicadas (45,5 % del archivo) y se corrigieron estaciones asignadas al departamento equivocado (Yopal estaba registrado en Arauca). El resultado son 1.292 promedios anuales de PM2.5 de 393 estaciones.

## Captura de pantalla

![Dashboard funcionando](captura_dashboard.png)

<!-- Reemplazar por una captura del dashboard publicado en Streamlit Community Cloud si se desea. -->

## Dashboard publicado

👉 **[Abrir el dashboard](https://tarea4-dashboard-w3uwnjfaizgx9fau3q8xq2.streamlit.app/)**

## Contenido del dashboard

| Sección | Qué muestra |
|---|---|
| Barra lateral | Filtros por departamento (selección múltiple), tipo de estación (lista desplegable), periodo de años y representatividad mínima (deslizadores) |
| Exploración de datos | Tabla filtrable, métricas de media, desviación estándar, registros, estaciones y % de registros sobre la norma, y descarga de los datos filtrados |
| Visualizaciones | 5 gráficos de la Tarea 3, Parte 3: barras por departamento, torta por categoría, boxplot por tipo de estación, dispersión concentración vs. excedencias y tendencia temporal |
| Validación estadística | Prueba t de Welch (fijas vs. indicativas) de la Tarea 3, Parte 1, explicada en lenguaje sencillo y recalculada con los filtros |
| Hallazgos | Narrativa para audiencia no técnica: ¿Qué analicé? ¿Qué encontré? ¿Qué significa? ¿Qué se recomendaría? |

## Hallazgos principales

1. **El PM2.5 ha bajado de forma real.** La media nacional pasó de unos 22 µg/m³ (2012–2016) a 12,1 µg/m³ en 2025. En las 15 estaciones con medición continua la caída es de 26,7 a 14,2 µg/m³, así que no se explica solo por la instalación de estaciones nuevas.
2. **El 91 % de los registros cumple la norma anual, pero los incumplimientos se concentran.** Antioquia (sobre todo el Valle de Aburrá) y Bogotá reúnen 81 de los 116 registros que superan 25 µg/m³ (70 %).
3. **Cumplir la norma no es lo mismo que tener aire sano.** Solo el 14,5 % de los registros alcanza el nivel bajo (≤ 10 µg/m³) de las metas de la OMS.
4. **Las estaciones fijas registran un poco más que las indicativas** (16,42 frente a 14,55 µg/m³). La diferencia es estadísticamente significativa (prueba t de Welch, p = 0,0097), pero pequeña en la práctica.
5. **La calidad de la base oficial condiciona las conclusiones.** Tiene duplicados, valores imposibles (5.006 µg/m³), departamentos mal asignados y una cobertura concentrada en pocas regiones.

## Instalación y ejecución local

1. Instalar Python 3.10 o superior.
2. Clonar el repositorio:
   ```bash
   git clone https://github.com/Ivansosax/Tarea4-dashboard.git
   cd Tarea4-dashboard
   ```
3. (Opcional) Crear y activar un entorno virtual:
   ```bash
   python -m venv venv
   # Windows
   venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```
4. Instalar las dependencias:
   ```bash
   pip install -r requirements.txt
   ```
5. Ejecutar el dashboard:
   ```bash
   streamlit run app.py
   ```
6. Abrir en el navegador `http://localhost:8501`.

## Estructura del repositorio

```
├── app.py                        # Código del dashboard
├── calidad_aire_colombia.csv     # Dataset original del IDEAM (10,4 MB)
├── requirements.txt              # Librerías necesarias
├── captura_dashboard.png         # Captura de pantalla
└── README.md
```

## Autor

- **Estudiante:** Ivan Leonardo Sosa Chinome
- **Curso:** Programación para el análisis de datos (203008069), grupo 50
- **Tutor:** Marco Fidel Pechene Rodriguez
- **Universidad:** Universidad Nacional Abierta y a Distancia (UNAD), ECBTI
- **Fecha:** diciembre de 2026
