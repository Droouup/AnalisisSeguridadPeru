# 🛡️ Seguridad en el Perú — Sistema de Inteligencia de Datos Integrado

Observatorio académico interactivo diseñado para el **Proyecto Final de Análisis de Datos**. Combina **Datos Abiertos oficiales del Estado Peruano** (MININTER / PNP / INEI) con **Web Scraping ético** (`robots.txt` + BeautifulSoup), consolidados en un **repositorio híbrido SQLite**, un **modelo analítico y predictivo** (`scikit-learn`) y un **dashboard ejecutivo en Streamlit**.

---

## 1. Arquitectura del Sistema

```text
analisisdeDatos/
├── app.py                     # Dashboard interactivo en Streamlit (5 vistas)
├── requirements.txt           # Dependencias de Python
├── .streamlit/config.toml     # Tema visual y configuración local (127.0.0.1)
├── DataSet_Indicadores...csv  # Dataset oficial MININTER / ONSC (156,253 registros)
├── data/
│   ├── seguridad_peru.db      # Repositorio híbrido SQLite (generado por ETL)
│   └── peru_departamentos.geojson # Geometría departamental del Perú para mapas
└── src/
    ├── dictionaries.py        # Traducción de códigos INDICADOR, AMBITO y UBIGEO_DASH
    ├── scraper.py             # Web Scraping ético con verificación de robots.txt
    ├── etl.py                 # Limpieza, cálculo de tasas y carga a SQLite
    ├── db.py                  # Consultas SQL parametrizadas (prevención SQLi)
    ├── model.py               # Índice Compuesto de Riesgo, K-Means y Pronóstico Ridge
    └── peru_map.py            # Mapa coroplético y esquema territorial del Perú
```

---

## 2. Componentes del Proyecto (Criterios de Evaluación)

### A. Datos Abiertos Oficiales (CSV + Diccionario de Códigos)
- **Fuente:** *Indicadores para Planes de Acción de Seguridad Ciudadana — Octubre 2026* (MININTER / Observatorio Nacional de Seguridad Ciudadana).
- **Volumen:** **156 253 registros** (años 2009–2026) en 4 niveles territoriales (`0`: Nacional, `1`: Regional — 26 regiones, `2`: Provincial — 196 provincias, `3`: Distrital — 1 891 distritos).
- **Decodificación automática:** Todos los códigos numéricos (`1`–`9` SIDPOL, `10`–`16` ENAPRES, `20`–`22` ENDES, `30`–`31` CEIC/Feminicidio, `40`–`80` factores de riesgo social, `101`–`113` RENAMU/SIPCOP-M, `201`–`210` SIUP) y códigos `UBIGEO_DASH` son traducidos a nombres legibles y tasas por cada 100 000 habitantes.

### B. Web Scraping Ético (`src/scraper.py`)
- Verifica explícitamente **`robots.txt`** (`urllib.robotparser`) antes de consultar cada dominio, usa un `User-Agent` académico identificable y aplica pausas respetuosas (*rate limiting*).
- Registra una **bitácora auditable** en SQLite (`scraping_audit_log`) visible en la pestaña **Fuentes de datos**.
- **Datos extraídos:**
  1. **Contexto territorial HTML** (*Wikipedia ES — Departamentos del Perú*): capital, superficie (km²) y densidad poblacional por departamento.
  2. **Noticias recientes no estructuradas** (*MININTER / Agencia Andina*): titulares clasificados automáticamente por **región** y **tipo de delito**.

### C. Repositorio Híbrido e Integración por Llave Común (`data/seguridad_peru.db`)
Las fuentes se integran en SQLite mediante la llave común **`dept_key`** (departamento normalizado) a través de la vista SQL `vw_seguridad_integrada`:
- `hechos_seguridad` ⨝ `dim_indicadores` ⨝ `dim_regiones` ⨝ `web_contexto_regional`
- `web_noticias_seguridad` vinculada por `dept_key` y `delito_detectado`.

### D. Modelado Analítico y Predictivo (`src/model.py`)
1. **Índice Compuesto de Riesgo Ciudadano (0–100) + K-Means (`k=4`):** Segmenta las 26 regiones en niveles **Crítico, Alto, Moderado y Bajo**, combinando tasas de patrimonio, extorsión, violencia familiar, homicidios, victimización ENAPRES y densidad territorial scrapeada.
2. **Modelo Predictivo Ridge:** Entrenado sobre series anuales completas (2018–2025) para proyectar el **cierre anual 2026** (contrastado contra el corte parcial de octubre 2026) y **2027**, reportando $R^2$ y MAE.

---

## 3. Cómo Ejecutar el Proyecto

```bash
# 1. Activar el entorno virtual
source .venv/bin/activate

# 2. (Opcional) Reconstruir la base de datos SQLite y ejecutar el Web Scraping
python -m src.etl

# 3. Iniciar el dashboard interactivo en Streamlit (localhost)
streamlit run app.py --server.address 127.0.0.1 --server.port 8501
```

Luego abre tu navegador en **http://127.0.0.1:8501**.

---

## 4. Guía rápida para exponer en equipo (3 estudiantes)
- **Estudiante 1 (Extracción, Diccionario y ETL):** Explica el CSV oficial (156k filas), cómo se tradujeron los códigos policiales y UBIGEOs, y muestra en vivo la pestaña **Fuentes de datos** (arquitectura SQLite, llave común `dept_key` y auditoría `robots.txt`).
- **Estudiante 2 (Análisis Exploratorio y Territorial):** Presenta las pestañas **Resumen** y **Tipos de delito** (concentración en Lima Metropolitana, dominio de delitos patrimoniales y violencia familiar Ley 30364, y diferencia entre volumen bruto vs. tasa por 100 000 habitantes).
- **Estudiante 3 (Modelado, Tendencias y Conclusiones):** Presenta **Regiones** (Índice Compuesto de Riesgo + Clústeres K-Means integrados con densidad scrapeada) y **Tendencias** (explosión de extorsión y delitos informáticos, pronóstico 2026–2027 y brecha de "cifra negra" ENAPRES vs. SIDPOL).
