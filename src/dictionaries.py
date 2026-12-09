"""Diccionarios oficiales de códigos MININTER/PNP/INEI y catálogo territorial del Perú.

Traduce los códigos numéricos de `AMBITO`, `INDICADOR` y `UBIGEO_DASH` del dataset
"Indicadores para Planes de Acción de Seguridad Ciudadana" (MININTER / ONSC).
"""

from __future__ import annotations

import unicodedata
from typing import Any

# ---------------------------------------------------------------------------
# 1. Ámbitos territoriales (AMBITO)
# ---------------------------------------------------------------------------
AMBITOS: dict[int, str] = {
    0: "Nacional",
    1: "Regional",
    2: "Provincial",
    3: "Distrital",
}

# ---------------------------------------------------------------------------
# 2. Regiones del Perú (UBIGEO_DASH para AMBITO = 1)
#    Nota: El código INEI 15 (Lima) se desagrega en el dataset en:
#    - 1501: Lima Metropolitana
#    - 1599: Lima Provincias
# ---------------------------------------------------------------------------
REGIONES_PERU: dict[int, dict[str, Any]] = {
    1: {
        "nombre": "Amazonas",
        "dept_inei": "01",
        "dept_key": "amazonas",
        "geojson_name": "AMAZONAS",
        "macrorregion": "Oriente",
        "lat": -5.98,
        "lon": -77.96,
    },
    2: {
        "nombre": "Áncash",
        "dept_inei": "02",
        "dept_key": "ancash",
        "geojson_name": "ANCASH",
        "macrorregion": "Centro",
        "lat": -9.32,
        "lon": -77.67,
    },
    3: {
        "nombre": "Apurímac",
        "dept_inei": "03",
        "dept_key": "apurimac",
        "geojson_name": "APURIMAC",
        "macrorregion": "Sur",
        "lat": -14.03,
        "lon": -73.08,
    },
    4: {
        "nombre": "Arequipa",
        "dept_inei": "04",
        "dept_key": "arequipa",
        "geojson_name": "AREQUIPA",
        "macrorregion": "Sur",
        "lat": -15.84,
        "lon": -72.47,
    },
    5: {
        "nombre": "Ayacucho",
        "dept_inei": "05",
        "dept_key": "ayacucho",
        "geojson_name": "AYACUCHO",
        "macrorregion": "Centro",
        "lat": -14.08,
        "lon": -74.08,
    },
    6: {
        "nombre": "Cajamarca",
        "dept_inei": "06",
        "dept_key": "cajamarca",
        "geojson_name": "CAJAMARCA",
        "macrorregion": "Norte",
        "lat": -6.43,
        "lon": -78.73,
    },
    7: {
        "nombre": "Callao",
        "dept_inei": "07",
        "dept_key": "callao",
        "geojson_name": "CALLAO",
        "macrorregion": "Lima y Callao",
        "lat": -12.05,
        "lon": -77.13,
    },
    8: {
        "nombre": "Cusco",
        "dept_inei": "08",
        "dept_key": "cusco",
        "geojson_name": "CUSCO",
        "macrorregion": "Sur",
        "lat": -13.19,
        "lon": -72.16,
    },
    9: {
        "nombre": "Huancavelica",
        "dept_inei": "09",
        "dept_key": "huancavelica",
        "geojson_name": "HUANCAVELICA",
        "macrorregion": "Centro",
        "lat": -13.02,
        "lon": -74.99,
    },
    10: {
        "nombre": "Huánuco",
        "dept_inei": "10",
        "dept_key": "huanuco",
        "geojson_name": "HUANUCO",
        "macrorregion": "Centro",
        "lat": -9.41,
        "lon": -76.03,
    },
    11: {
        "nombre": "Ica",
        "dept_inei": "11",
        "dept_key": "ica",
        "geojson_name": "ICA",
        "macrorregion": "Centro",
        "lat": -14.33,
        "lon": -75.50,
    },
    12: {
        "nombre": "Junín",
        "dept_inei": "12",
        "dept_key": "junin",
        "geojson_name": "JUNIN",
        "macrorregion": "Centro",
        "lat": -11.53,
        "lon": -74.88,
    },
    13: {
        "nombre": "La Libertad",
        "dept_inei": "13",
        "dept_key": "la libertad",
        "geojson_name": "LA LIBERTAD",
        "macrorregion": "Norte",
        "lat": -7.91,
        "lon": -78.38,
    },
    14: {
        "nombre": "Lambayeque",
        "dept_inei": "14",
        "dept_key": "lambayeque",
        "geojson_name": "LAMBAYEQUE",
        "macrorregion": "Norte",
        "lat": -6.36,
        "lon": -79.82,
    },
    1501: {
        "nombre": "Lima Metropolitana",
        "dept_inei": "15",
        "dept_key": "lima",
        "geojson_name": "LIMA",
        "macrorregion": "Lima y Callao",
        "lat": -12.05,
        "lon": -77.04,
    },
    1599: {
        "nombre": "Lima Provincias",
        "dept_inei": "15",
        "dept_key": "lima",
        "geojson_name": "LIMA",
        "macrorregion": "Lima y Callao",
        "lat": -11.45,
        "lon": -76.70,
    },
    16: {
        "nombre": "Loreto",
        "dept_inei": "16",
        "dept_key": "loreto",
        "geojson_name": "LORETO",
        "macrorregion": "Oriente",
        "lat": -4.11,
        "lon": -74.43,
    },
    17: {
        "nombre": "Madre de Dios",
        "dept_inei": "17",
        "dept_key": "madre de dios",
        "geojson_name": "MADRE DE DIOS",
        "macrorregion": "Oriente",
        "lat": -11.97,
        "lon": -70.54,
    },
    18: {
        "nombre": "Moquegua",
        "dept_inei": "18",
        "dept_key": "moquegua",
        "geojson_name": "MOQUEGUA",
        "macrorregion": "Sur",
        "lat": -16.86,
        "lon": -70.85,
    },
    19: {
        "nombre": "Pasco",
        "dept_inei": "19",
        "dept_key": "pasco",
        "geojson_name": "PASCO",
        "macrorregion": "Centro",
        "lat": -10.40,
        "lon": -75.30,
    },
    20: {
        "nombre": "Piura",
        "dept_inei": "20",
        "dept_key": "piura",
        "geojson_name": "PIURA",
        "macrorregion": "Norte",
        "lat": -5.13,
        "lon": -80.32,
    },
    21: {
        "nombre": "Puno",
        "dept_inei": "21",
        "dept_key": "puno",
        "geojson_name": "PUNO",
        "macrorregion": "Sur",
        "lat": -14.92,
        "lon": -69.96,
    },
    22: {
        "nombre": "San Martín",
        "dept_inei": "22",
        "dept_key": "san martin",
        "geojson_name": "SAN MARTIN",
        "macrorregion": "Oriente",
        "lat": -7.03,
        "lon": -76.72,
    },
    23: {
        "nombre": "Tacna",
        "dept_inei": "23",
        "dept_key": "tacna",
        "geojson_name": "TACNA",
        "macrorregion": "Sur",
        "lat": -17.64,
        "lon": -70.28,
    },
    24: {
        "nombre": "Tumbes",
        "dept_inei": "24",
        "dept_key": "tumbes",
        "geojson_name": "TUMBES",
        "macrorregion": "Norte",
        "lat": -3.86,
        "lon": -80.54,
    },
    25: {
        "nombre": "Ucayali",
        "dept_inei": "25",
        "dept_key": "ucayali",
        "geojson_name": "UCAYALI",
        "macrorregion": "Oriente",
        "lat": -9.62,
        "lon": -73.44,
    },
}

DEPT_INEI_TO_NAME: dict[str, str] = {
    "01": "Amazonas",
    "02": "Áncash",
    "03": "Apurímac",
    "04": "Arequipa",
    "05": "Ayacucho",
    "06": "Cajamarca",
    "07": "Callao",
    "08": "Cusco",
    "09": "Huancavelica",
    "10": "Huánuco",
    "11": "Ica",
    "12": "Junín",
    "13": "La Libertad",
    "14": "Lambayeque",
    "15": "Lima",
    "16": "Loreto",
    "17": "Madre de Dios",
    "18": "Moquegua",
    "19": "Pasco",
    "20": "Piura",
    "21": "Puno",
    "22": "San Martín",
    "23": "Tacna",
    "24": "Tumbes",
    "25": "Ucayali",
}

# ---------------------------------------------------------------------------
# 3. Diccionario completo de INDICADOR (codificación MININTER / ONSC)
# ---------------------------------------------------------------------------
INDICADORES: dict[int, dict[str, Any]] = {
    # --- Delitos denunciados (SIDPOL - Policía Nacional del Perú) ---
    1: {
        "nombre_corto": "Trata de personas",
        "descripcion": "Tasa de denuncias por el delito de trata de personas por cada 100 mil habitantes (ámbito regional).",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#6366F1",
    },
    2: {
        "nombre_corto": "Delitos contra el patrimonio",
        "descripcion": "Tasa de denuncias por el delito contra el patrimonio por cada mil habitantes (hurto, robo, estafa, apropiación ilícita).",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#2563EB",
    },
    3: {
        "nombre_corto": "Violencia física (Ley 30364)",
        "descripcion": "Tasa de denuncias de violencia física por cada mil habitantes, en el marco de la Ley 30364.",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#0D9488",
    },
    4: {
        "nombre_corto": "Violencia psicológica (Ley 30364)",
        "descripcion": "Tasa de denuncias de violencia psicológica por cada mil habitantes, en el marco de la Ley 30364.",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#3B82F6",
    },
    5: {
        "nombre_corto": "Violencia sexual (Ley 30364)",
        "descripcion": "Tasa de denuncias de violencia sexual por cada mil habitantes, en el marco de la Ley 30364.",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#EC4899",
    },
    6: {
        "nombre_corto": "Microcomercialización de drogas",
        "descripcion": "Tasa de denuncias por el delito de microcomercialización de drogas por cada mil habitantes.",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#8B5CF6",
    },
    7: {
        "nombre_corto": "Extorsión",
        "descripcion": "Tasa de denuncias por el delito de extorsión por cada mil habitantes (ámbito regional, provincial y distrital).",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#EF4444",
    },
    8: {
        "nombre_corto": "Secuestro",
        "descripcion": "Tasa de denuncias por el delito de secuestro por cada mil habitantes (ámbito regional, provincial y distrital).",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#F59E0B",
    },
    9: {
        "nombre_corto": "Delitos informáticos",
        "descripcion": "Tasa de denuncias por delitos informáticos por cada mil habitantes (ámbito regional, provincial y distrital).",
        "grupo": "Delitos (SIDPOL)",
        "unidad": "Denuncias",
        "es_delito_sidpol": True,
        "fuente_oficial": "SIDPOL - PNP",
        "color": "#0EA5E9",
    },
    # --- Victimización (ENAPRES - INEI) ---
    10: {
        "nombre_corto": "Victimización total (%)",
        "descripcion": "Porcentaje de victimización (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#1D4ED8",
    },
    11: {
        "nombre_corto": "Victimización con armas de fuego (%)",
        "descripcion": "Porcentaje de victimización por armas de fuego (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#DC2626",
    },
    12: {
        "nombre_corto": "Robo de dinero, cartera o celular (%)",
        "descripcion": "Porcentaje de victimización por el delito de robo e intento de robo de dinero, cartera y celular (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#2563EB",
    },
    13: {
        "nombre_corto": "Robo de vehículos (%)",
        "descripcion": "Porcentaje de victimización por robo o intento de robo de vehículos (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#0284C7",
    },
    14: {
        "nombre_corto": "Victimización por estafa (%)",
        "descripcion": "Porcentaje de victimización por estafa (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#0D9488",
    },
    15: {
        "nombre_corto": "Robo de vivienda (%)",
        "descripcion": "Porcentaje de victimización por robo o intento de robo de vivienda (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#7C3AED",
    },
    16: {
        "nombre_corto": "Robo de negocios (%)",
        "descripcion": "Porcentaje de víctimas de robo de negocios (ámbito regional).",
        "grupo": "Victimización (ENAPRES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAPRES - INEI",
        "color": "#EA580C",
    },
    # --- Violencia contra la mujer (ENDES - INEI) ---
    20: {
        "nombre_corto": "Violencia física contra la mujer (%)",
        "descripcion": "Porcentaje de violencia física contra la mujer (ámbito regional).",
        "grupo": "Violencia contra la Mujer (ENDES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENDES - INEI",
        "color": "#E11D48",
    },
    21: {
        "nombre_corto": "Violencia psicológica contra la mujer (%)",
        "descripcion": "Porcentaje de violencia psicológica contra la mujer (ámbito regional).",
        "grupo": "Violencia contra la Mujer (ENDES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENDES - INEI",
        "color": "#DB2777",
    },
    22: {
        "nombre_corto": "Violencia sexual contra la mujer (%)",
        "descripcion": "Porcentaje de violencia sexual contra la mujer (ámbito regional).",
        "grupo": "Violencia contra la Mujer (ENDES)",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENDES - INEI",
        "color": "#9333EA",
    },
    # --- Delitos contra la vida (CEIC / Feminicidio) ---
    30: {
        "nombre_corto": "Homicidios",
        "descripcion": "Tasa de homicidios por cada 100 mil habitantes (regional/provincial) y por cada mil habitantes (distrital).",
        "grupo": "Homicidios y Feminicidios",
        "unidad": "Casos / Tasa 100k",
        "es_delito_sidpol": False,
        "fuente_oficial": "CEIC - INEI/MININTER",
        "color": "#B91C1C",
    },
    31: {
        "nombre_corto": "Feminicidios",
        "descripcion": "Número de feminicidios (ámbito regional, provincial y distrital).",
        "grupo": "Homicidios y Feminicidios",
        "unidad": "Casos",
        "es_delito_sidpol": False,
        "fuente_oficial": "CEIC / MIMP",
        "color": "#9F1239",
    },
    # --- Factores de riesgo social ---
    40: {
        "nombre_corto": "Jóvenes NINI 15-29 años (%)",
        "descripcion": "Porcentaje de población joven entre 15 a 29 años que ni estudia ni trabaja (ámbito regional).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAHO - INEI",
        "color": "#D97706",
    },
    50: {
        "nombre_corto": "Consumo de drogas legales escolares (%)",
        "descripcion": "Porcentaje de prevalencia de consumo de drogas legales en estudiantes de secundaria (ámbito regional).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "DEVIDA",
        "color": "#CA8A04",
    },
    51: {
        "nombre_corto": "Consumo de drogas ilegales escolares (%)",
        "descripcion": "Porcentaje de prevalencia de consumo de drogas ilegales en estudiantes de secundaria (ámbito regional).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "DEVIDA",
        "color": "#B45309",
    },
    60: {
        "nombre_corto": "Deserción escolar secundaria ENAHO (%)",
        "descripcion": "Porcentaje de deserción escolar en adolescentes de secundaria EBR - ENAHO (ámbito regional).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "ENAHO - MINEDU",
        "color": "#059669",
    },
    70: {
        "nombre_corto": "Deserción escolar secundaria MINEDU (%)",
        "descripcion": "Porcentaje de deserción escolar en adolescentes de secundaria EBR - MINEDU (provincial y distrital).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Porcentaje (%)",
        "es_delito_sidpol": False,
        "fuente_oficial": "MINEDU",
        "color": "#10B981",
    },
    80: {
        "nombre_corto": "Violencia escolar (SISEVE)",
        "descripcion": "Número de casos reportados de violencia escolar (ámbito regional, provincial y distrital).",
        "grupo": "Factores de Riesgo Social",
        "unidad": "Casos",
        "es_delito_sidpol": False,
        "fuente_oficial": "SISEVE - MINEDU",
        "color": "#4F46E5",
    },
    # --- Capacidad Municipal de Serenazgo (RENAMU / SIPCOPM) ---
    101: {
        "nombre_corto": "Municipalidades con serenazgo",
        "descripcion": "Número de municipalidades con servicio de serenazgo (ámbito regional, provincial y distrital).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Municipalidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#0F766E",
    },
    102: {
        "nombre_corto": "Efectivos de serenazgo",
        "descripcion": "Número total de efectivos de serenazgo municipal registrados (RENAMU).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Efectivos",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#0D9488",
    },
    103: {
        "nombre_corto": "Vehículos de serenazgo",
        "descripcion": "Número de unidades móviles y vehículos operativos de serenazgo (RENAMU).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Vehículos",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#14B8A6",
    },
    104: {
        "nombre_corto": "Infraestructura municipal de seguridad (104)",
        "descripcion": "Indicador de infraestructura y equipamiento municipal de seguridad ciudadana (RENAMU - Código 104).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#2DD4BF",
    },
    105: {
        "nombre_corto": "Equipos de comunicación / cámaras (105)",
        "descripcion": "Equipos operativos de apoyo y comunicación municipal de serenazgo (RENAMU - Código 105).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Equipos",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#0891B2",
    },
    106: {
        "nombre_corto": "Centrales de seguridad municipal (106)",
        "descripcion": "Centrales o puestos operativos de seguridad ciudadana municipal (RENAMU - Código 106).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#0284C7",
    },
    107: {
        "nombre_corto": "Cámaras de videovigilancia (107)",
        "descripcion": "Número de cámaras de videovigilancia operativas registradas en municipalidades (RENAMU - Código 107).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Cámaras",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#0369A1",
    },
    108: {
        "nombre_corto": "Equipamiento serenazgo (108)",
        "descripcion": "Indicador complementario de equipamiento municipal de serenazgo (RENAMU - Código 108).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#075985",
    },
    109: {
        "nombre_corto": "Equipamiento serenazgo (109)",
        "descripcion": "Indicador complementario de recursos operativos municipales (RENAMU - Código 109).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#1E40AF",
    },
    110: {
        "nombre_corto": "Equipamiento serenazgo (110)",
        "descripcion": "Indicador complementario de infraestructura local de seguridad (RENAMU - Código 110).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#1D4ED8",
    },
    111: {
        "nombre_corto": "Equipamiento serenazgo (111)",
        "descripcion": "Indicador complementario de soporte logístico municipal (RENAMU - Código 111).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#2563EB",
    },
    112: {
        "nombre_corto": "Equipamiento serenazgo (112)",
        "descripcion": "Indicador complementario de cobertura municipal (RENAMU - Código 112).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "RENAMU - INEI",
        "color": "#3B82F6",
    },
    113: {
        "nombre_corto": "Unidades en patrullaje SIPCOP-M",
        "descripcion": "Unidades vehiculares de patrullaje municipal monitoreadas por GPS (SIPCOP-M, 2026).",
        "grupo": "Capacidad Municipal (RENAMU)",
        "unidad": "Unidades GPS",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIPCOP-M - MININTER",
        "color": "#0EA5E9",
    },
    # --- Infraestructura y Unidades Policiales (SIUP - PNP) ---
    201: {
        "nombre_corto": "Comisarías PNP (SIUP)",
        "descripcion": "Número de comisarías y dependencias policiales registradas (SIUP - Código 201).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Dependencias",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#334155",
    },
    202: {
        "nombre_corto": "Efectivos policiales asignados (SIUP)",
        "descripcion": "Personal policial asignado a comisarías y unidades de seguridad (SIUP - Código 202).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Efectivos",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#475569",
    },
    203: {
        "nombre_corto": "Unidades policiales especializadas (203)",
        "descripcion": "Unidades policiales de soporte territorial (SIUP - Código 203).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    204: {
        "nombre_corto": "Recursos operativos PNP (204)",
        "descripcion": "Indicador de recursos operativos policiales (SIUP - Código 204).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    205: {
        "nombre_corto": "Vehículos / patrulleros PNP (205)",
        "descripcion": "Unidades móviles policiales en comisarías (SIUP - Código 205).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Vehículos",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    206: {
        "nombre_corto": "Recursos operativos PNP (206)",
        "descripcion": "Indicador logístico de unidades policiales (SIUP - Código 206).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    207: {
        "nombre_corto": "Recursos operativos PNP (207)",
        "descripcion": "Indicador logístico de unidades policiales (SIUP - Código 207).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    208: {
        "nombre_corto": "Recursos operativos PNP (208)",
        "descripcion": "Indicador logístico de unidades policiales (SIUP - Código 208).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    209: {
        "nombre_corto": "Recursos operativos PNP (209)",
        "descripcion": "Indicador logístico de unidades policiales (SIUP - Código 209).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
    210: {
        "nombre_corto": "Equipamiento / movilidad PNP (210)",
        "descripcion": "Indicador de equipamiento y movilidad policial (SIUP - Código 210).",
        "grupo": "Infraestructura Policial (SIUP)",
        "unidad": "Unidades",
        "es_delito_sidpol": False,
        "fuente_oficial": "SIUP - PNP",
        "color": "#64748B",
    },
}

SIDPOL_DELITO_CODES: list[int] = [1, 2, 3, 4, 5, 6, 7, 8, 9]


def normalize_key(text: str) -> str:
    """Normaliza nombres de departamentos para llaves comunes de integración."""
    if not text:
        return ""
    cleaned = unicodedata.normalize("NFKD", str(text))
    cleaned = "".join(ch for ch in cleaned if not unicodedata.combining(ch))
    cleaned = cleaned.lower().strip()
    # Unificar variantes comunes de Lima, Callao y Cusco/Cuzco
    if cleaned in {"lima metropolitana", "lima provincias", "departamento de lima", "region lima"}:
        return "lima"
    if "callao" in cleaned:
        return "callao"
    if cleaned == "cuzco":
        return "cusco"
    return cleaned


def ubigeo_to_region_code(ambito: int, ubigeo: int) -> int:
    """Mapea cualquier UBIGEO_DASH (regional, provincial o distrital) a su región (AMBITO=1)."""
    if ambito == 0 or ubigeo == 0:
        return 0
    if ambito == 1:
        return ubigeo
    # Para AMBITO 2 (provincial) y 3 (distrital), UBIGEO tiene 5 o 6 dígitos: DD PP dd
    s = str(ubigeo).zfill(6)
    dept = int(s[:2])
    prov = int(s[2:4])
    if dept == 15:
        return 1501 if prov == 1 else 1599
    return dept


def region_name_from_code(region_code: int) -> str:
    """Devuelve el nombre oficial de la región dado su código regional."""
    if region_code == 0:
        return "Nacional"
    meta = REGIONES_PERU.get(region_code)
    return meta["nombre"] if meta else f"Región {region_code}"
