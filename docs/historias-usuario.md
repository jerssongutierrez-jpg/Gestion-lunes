# Historias de Usuario — ICFES Saber 11

## Resumen de iteraciones

| Iteración | HUs | Semanas | Enfoque |
|-----------|-----|---------|---------|
| Sprint 1 | HU-01 → HU-07 | 4–5 | Requerimientos, diseño, exploración inicial |
| Sprint 2 | HU-08 → HU-16 | 6–9 | ETL completo, estadísticas, primeras visualizaciones |
| Sprint 3 | HU-17 → HU-26 | 10–13 | Modelo predictivo, dashboard completo, PostgreSQL |
| Sprint 4 | HU-27 → HU-30 | 14–15 | Pruebas, usabilidad, despliegue |

## Historias de usuario completas

| ID | Rol | Deseo... | Para... | Estado en app |
|----|-----|----------|---------|---------------|
| HU-01 | Analista | Visualizar el puntaje global promedio por año (2010-2022) | Identificar tendencias de rendimiento | ✅ Tab Tendencias |
| HU-02 | Analista | Filtrar resultados por departamento o municipio | Comparar el desempeño entre regiones | ✅ Sidebar + Tab Geografía |
| HU-03 | Rector | Ver ranking de instituciones por puntaje promedio | Identificar instituciones con mejor/peor desempeño | ✅ Tab Instituciones |
| HU-04 | Analista | Visualizar resultados por área evaluada | Detectar áreas con mayor debilidad nacional | ✅ Tab Desempeño por área |
| HU-05 | Rector | Comparar institución específica con promedio nacional | Evaluar posición relativa de la institución | ✅ Tab Instituciones |
| HU-06 | Analista | Filtrar datos por género | Analizar brechas de rendimiento entre géneros | ✅ Sidebar |
| HU-07 | Analista | Filtrar datos por zona (urbana/rural) | Identificar brechas educativas por contexto | ✅ Sidebar |
| HU-08 | Rector | Ver proyección del puntaje esperado para 2026 | Anticipar resultados y planificar estrategias | ✅ Tab Modelo y proyección |
| HU-09 | Analista | Descargar reportes en PDF o Excel | Compartir resultados con otras personas | ✅ Tab Exportar |
| HU-10 | Analista | Visualizar distribución de puntajes mediante histogramas | Entender la dispersión del rendimiento | ✅ Tab Desempeño por área |
| HU-11 | Rector | Ver porcentaje de estudiantes en cada nivel de desempeño (A, A-, B, C) | Conocer distribución por categorías | ✅ Tab Desempeño por área |
| HU-12 | Analista | Filtrar por estrato socioeconómico | Analizar impacto del nivel socioeconómico | ✅ Sidebar |
| HU-13 | Analista | Visualizar correlación entre acceso a internet y puntaje global | Validar hipótesis sobre conectividad | ✅ Tab Equidad y factores |
| HU-14 | Rector | Recibir alertas cuando institución baja del promedio nacional | Actuar de forma proactiva ante resultados críticos | ✅ Tab Resumen ejecutivo |
| HU-15 | Analista | Ver mapa de calor por departamento con puntajes promedio | Identificar regiones con mayor rezago | ✅ Tab Geografía (barras coloreadas) |
| HU-16 | Analista | Comparar rendimiento entre dos periodos seleccionados | Medir avance o retroceso entre años | ✅ Tab Tendencias |
| HU-17 | Rector | Exportar datos filtrados a CSV | Realizar análisis adicionales externos | ✅ Tab Exportar |
| HU-18 | Analista | Visualizar evolución del puntaje de Inglés por año | Evaluar impacto de políticas de bilingüismo | ✅ Tab Tendencias |
| HU-19 | Analista | Ver gráfico de dispersión: nivel educativo padres vs puntaje | Analizar factor familiar como predictor | ✅ Tab Equidad y factores |
| HU-20 | Rector | Ver cuáles áreas tienen mayor varianza entre instituciones | Enfocar recursos en áreas más críticas | ✅ Tab Desempeño por área |
| HU-21 | Analista | Aplicar filtros combinados (año + región + área) | Realizar análisis multivariables en una consulta | ✅ Sidebar (todos los filtros) |
| HU-22 | Analista | Ver precisión y métricas del modelo predictivo (R², MAE, RMSE) | Evaluar confiabilidad de proyecciones | ✅ Tab Modelo y proyección |
| HU-23 | Rector | Ingresar datos de institución para obtener predicción personalizada | Planificar estrategias específicas | ✅ Tab Modelo y proyección |
| HU-24 | Analista | Visualizar tendencias de Lectura Crítica por género y año | Detectar brechas de género en comprensión lectora | ✅ Tab Equidad y factores |
| HU-25 | Analista | Ver número total de estudiantes evaluados por año | Contextualizar promedios con tamaño de población | ✅ Tab Resumen ejecutivo |
| HU-26 | Rector | Consultar instituciones con mayor mejora entre 2010-2022 | Identificar buenas prácticas replicables | ✅ Tab Instituciones |
| HU-27 | Analista | Ver puntaje promedio por tipo de colegio (público/privado) | Analizar impacto del tipo de institución | ✅ Tab Instituciones |
| HU-28 | Analista | Visualizar curva de aprendizaje del modelo predictivo | Verificar que el modelo no presente overfitting | ✅ Tab Modelo y proyección |
| HU-29 | Rector | Recibir resumen ejecutivo automatizado con hallazgos relevantes | Compartir información clave con equipo directivo | ✅ Tab Resumen ejecutivo |
| HU-30 | Analista | Navegar el dashboard desde dispositivo móvil sin pérdida de funcionalidad | Acceder a datos en cualquier momento | ✅ React responsive (sidebar colapsable en móvil, grid 1-col bajo md:) |

## Pestañas del dashboard y sus HUs

| Pestaña / Ruta | HUs cubiertas |
|---------|---------------|
| Resumen ejecutivo `/` | HU-14, HU-25, HU-29 |
| Tendencias `/tendencias` | HU-01, HU-16, HU-18 |
| Geografía `/geografia` | HU-02, HU-15 |
| Instituciones `/instituciones` | HU-03, HU-05, HU-26, HU-27 |
| Desempeño por área `/areas` | HU-04, HU-10, HU-11, HU-20 |
| Equidad y factores `/equidad` | HU-06, HU-07, HU-12 (sidebar), HU-13, HU-19, HU-24 |
| Modelo y proyección `/modelo` | HU-08, HU-22, HU-23, HU-28 |
| Exportar `/exportar` | HU-09, HU-17 |
| Sidebar (filtros globales) | HU-02, HU-06, HU-07, HU-12, HU-21 |

> **Nota tecnológica**: el dashboard fue reimplementado en React 19 + TypeScript + Vite (antes era Streamlit). El backend pasó de SQLAlchemy + PostgreSQL a FastAPI + DuckDB + Parquet para el runtime de la API.
