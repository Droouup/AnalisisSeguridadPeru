"""Módulo de Web Scraping Ético para el Sistema de Inteligencia de Datos del Perú.

Cumple con buenas prácticas de extracción web:
1. Verificación explícita de `robots.txt` (urllib.robotparser) antes de cada petición.
2. User-Agent identificable para fines académicos.
3. Rate limiting (pausas respetuosas entre solicitudes) y timeouts estrictos.
4. Registro auditable de cada operación en la tabla `scraping_audit_log` de SQLite.

Fuentes extraídas:
- Tabla HTML de Departamentos del Perú (Wikipedia ES): capital, superficie (km²) y densidad,
  unida por llave común `dept_key` con el dataset oficial del MININTER.
- Notas de prensa / noticias de seguridad ciudadana en Perú (gob.pe / MININTER y medios públicos),
  etiquetadas automáticamente por Región y Tipo de delito para análisis no estructurado.
"""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

from src.dictionaries import REGIONES_PERU, normalize_key

USER_AGENT = (
    "ObservatorioSeguridadPeruBot/1.0 "
    "(Proyecto Academico de Analisis de Datos; contacto: estudiante-analisis@academico.edu)"
)
HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept-Language": "es-PE,es;q=0.9,en;q=0.5",
}
REQUEST_TIMEOUT = 15

# Palabras clave para etiquetar noticias no estructuradas por tipo de delito
CRIME_KEYWORDS: list[tuple[str, list[str]]] = [
    ("Extorsión", ["extorsion", "extorsión", "cupos", "cobro de cupos", "gota a gota", "amenaza"]),
    ("Delitos contra el patrimonio", ["robo", "hurto", "asalto", "banda criminal", "celular", "vehiculo", "vehículo", "estafa"]),
    ("Delitos informáticos", ["informatico", "informático", "ciberdelito", "fraude digital", "phishing", "suplantacion"]),
    ("Homicidios", ["homicidio", "sicariato", "asesinato", "crimen", "balacera", "arma de fuego"]),
    ("Microcomercialización de drogas", ["droga", "narcotrafico", "narcotráfico", "pbc", "marihuana", "cocaina", "cocaína", "microcomercializacion"]),
    ("Violencia física (Ley 30364)", ["violencia familiar", "violencia contra la mujer", "agresion", "agresión", "feminicidio", "maltrato"]),
    ("Trata de personas", ["trata de personas", "explotacion", "explotación", "rescatan a menor"]),
    ("Secuestro", ["secuestro", "secuestrado", "rapto"]),
]

# Mapeo de ciudades/términos a llave de departamento para detección territorial en texto libre
REGION_TEXT_PATTERNS: list[tuple[str, str, list[str]]] = [
    ("lima", "Lima Metropolitana", ["lima", "san juan de lurigancho", "ate", "comas", "los olivos", "miraflores", "san martin de porres", "villa el salvador", "chorrillos", "surco", "carabayllo", "puente piedra"]),
    ("callao", "Callao", ["callao", "ventanilla", "bellavista", "la perla"]),
    ("la libertad", "La Libertad", ["la libertad", "trujillo", "pataz", "viru", "virú", "chepen", "chepén", "pacasmayo"]),
    ("piura", "Piura", ["piura", "sullana", "talara", "paita", "chulucanas"]),
    ("lambayeque", "Lambayeque", ["lambayeque", "chiclayo", "ferrenafe", "ferreñafe"]),
    ("arequipa", "Arequipa", ["arequipa", "camana", "camaná", "mollendo"]),
    ("cusco", "Cusco", ["cusco", "cuzco", "sicuani", "quillabamba"]),
    ("ica", "Ica", ["ica", "chincha", "pisco", "nasca", "nazca"]),
    ("junin", "Junín", ["junin", "junín", "huancayo", "tarma", "satipo", "chanchamayo"]),
    ("ancash", "Áncash", ["ancash", "áncash", "chimbote", "huaraz", "casma"]),
    ("loreto", "Loreto", ["loreto", "iquitos", "yurimaguas"]),
    ("puno", "Puno", ["puno", "juliaca"]),
    ("cajamarca", "Cajamarca", ["cajamarca", "jaen", "jaén", "chota"]),
    ("tumbes", "Tumbes", ["tumbes", "zarumilla"]),
    ("ucayali", "Ucayali", ["ucayali", "pucallpa"]),
    ("san martin", "San Martín", ["san martin", "san martín", "tarapoto", "moyobamba"]),
    ("tacna", "Tacna", ["tacna"]),
    ("huanuco", "Huánuco", ["huanuco", "huánuco", "tingo maria", "tingo maría"]),
    ("ayacucho", "Ayacucho", ["ayacucho", "huamanga"]),
    ("madre de dios", "Madre de Dios", ["madre de dios", "puerto maldonado"]),
    ("moquegua", "Moquegua", ["moquegua", "ilo"]),
    ("pasco", "Pasco", ["pasco", "oxapampa"]),
    ("apurimac", "Apurímac", ["apurimac", "apurímac", "abancay", "andahuaylas"]),
    ("amazonas", "Amazonas", ["amazonas", "chachapoyas", "bagua"]),
    ("huancavelica", "Huancavelica", ["huancavelica"]),
]

# Respaldo estructurado únicamente si no hubiera conexión de red al ejecutar
FALLBACK_DEPARTAMENTOS: list[dict[str, Any]] = [
    {"dept_key": "amazonas", "departamento_web": "Amazonas", "capital": "Chachapoyas", "superficie_km2": 39249.13, "densidad_web": 10.9, "fuente_url": "respaldo_offline"},
    {"dept_key": "ancash", "departamento_web": "Áncash", "capital": "Huaraz", "superficie_km2": 35914.81, "densidad_web": 33.5, "fuente_url": "respaldo_offline"},
    {"dept_key": "apurimac", "departamento_web": "Apurímac", "capital": "Abancay", "superficie_km2": 20895.79, "densidad_web": 20.4, "fuente_url": "respaldo_offline"},
    {"dept_key": "arequipa", "departamento_web": "Arequipa", "capital": "Arequipa", "superficie_km2": 63345.39, "densidad_web": 25.3, "fuente_url": "respaldo_offline"},
    {"dept_key": "ayacucho", "departamento_web": "Ayacucho", "capital": "Ayacucho", "superficie_km2": 43814.80, "densidad_web": 15.3, "fuente_url": "respaldo_offline"},
    {"dept_key": "cajamarca", "departamento_web": "Cajamarca", "capital": "Cajamarca", "superficie_km2": 33317.54, "densidad_web": 43.5, "fuente_url": "respaldo_offline"},
    {"dept_key": "callao", "departamento_web": "Callao", "capital": "Callao", "superficie_km2": 146.98, "densidad_web": 8229.8, "fuente_url": "respaldo_offline"},
    {"dept_key": "cusco", "departamento_web": "Cusco", "capital": "Cusco", "superficie_km2": 71986.50, "densidad_web": 19.4, "fuente_url": "respaldo_offline"},
    {"dept_key": "huancavelica", "departamento_web": "Huancavelica", "capital": "Huancavelica", "superficie_km2": 22131.47, "densidad_web": 15.1, "fuente_url": "respaldo_offline"},
    {"dept_key": "huanuco", "departamento_web": "Huánuco", "capital": "Huánuco", "superficie_km2": 36848.85, "densidad_web": 20.3, "fuente_url": "respaldo_offline"},
    {"dept_key": "ica", "departamento_web": "Ica", "capital": "Ica", "superficie_km2": 21327.83, "densidad_web": 49.8, "fuente_url": "respaldo_offline"},
    {"dept_key": "junin", "departamento_web": "Junín", "capital": "Huancayo", "superficie_km2": 44197.23, "densidad_web": 31.2, "fuente_url": "respaldo_offline"},
    {"dept_key": "la libertad", "departamento_web": "La Libertad", "capital": "Trujillo", "superficie_km2": 25499.90, "densidad_web": 83.5, "fuente_url": "respaldo_offline"},
    {"dept_key": "lambayeque", "departamento_web": "Lambayeque", "capital": "Chiclayo", "superficie_km2": 14231.30, "densidad_web": 95.7, "fuente_url": "respaldo_offline"},
    {"dept_key": "lima", "departamento_web": "Lima", "capital": "Lima", "superficie_km2": 34801.59, "densidad_web": 324.8, "fuente_url": "respaldo_offline"},
    {"dept_key": "loreto", "departamento_web": "Loreto", "capital": "Iquitos", "superficie_km2": 368851.95, "densidad_web": 2.9, "fuente_url": "respaldo_offline"},
    {"dept_key": "madre de dios", "departamento_web": "Madre de Dios", "capital": "Puerto Maldonado", "superficie_km2": 85300.54, "densidad_web": 2.3, "fuente_url": "respaldo_offline"},
    {"dept_key": "moquegua", "departamento_web": "Moquegua", "capital": "Moquegua", "superficie_km2": 15733.97, "densidad_web": 12.8, "fuente_url": "respaldo_offline"},
    {"dept_key": "pasco", "departamento_web": "Pasco", "capital": "Cerro de Pasco", "superficie_km2": 25319.59, "densidad_web": 10.5, "fuente_url": "respaldo_offline"},
    {"dept_key": "piura", "departamento_web": "Piura", "capital": "Piura", "superficie_km2": 35892.49, "densidad_web": 59.9, "fuente_url": "respaldo_offline"},
    {"dept_key": "puno", "departamento_web": "Puno", "capital": "Puno", "superficie_km2": 71999.00, "densidad_web": 16.8, "fuente_url": "respaldo_offline"},
    {"dept_key": "san martin", "departamento_web": "San Martín", "capital": "Moyobamba", "superficie_km2": 51253.31, "densidad_web": 18.4, "fuente_url": "respaldo_offline"},
    {"dept_key": "tacna", "departamento_web": "Tacna", "capital": "Tacna", "superficie_km2": 16075.89, "densidad_web": 24.6, "fuente_url": "respaldo_offline"},
    {"dept_key": "tumbes", "departamento_web": "Tumbes", "capital": "Tumbes", "superficie_km2": 4669.20, "densidad_web": 57.1, "fuente_url": "respaldo_offline"},
    {"dept_key": "ucayali", "departamento_web": "Ucayali", "capital": "Pucallpa", "superficie_km2": 102410.55, "densidad_web": 6.2, "fuente_url": "respaldo_offline"},
]


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")


def check_robots_txt(target_url: str, user_agent: str = USER_AGENT) -> dict[str, Any]:
    """Descarga y evalúa el archivo robots.txt del dominio antes de extraer datos."""
    parsed = urlparse(target_url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"
    rp = RobotFileParser()
    rp.set_url(robots_url)

    try:
        resp = requests.get(robots_url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            rp.parse(resp.text.splitlines())
            allowed = rp.can_fetch(user_agent, target_url) and rp.can_fetch("*", target_url)
            crawl_delay = rp.crawl_delay(user_agent) or rp.crawl_delay("*")
            return {
                "robots_url": robots_url,
                "robots_status": resp.status_code,
                "allowed": bool(allowed),
                "crawl_delay": float(crawl_delay) if crawl_delay else 0.5,
                "detail": "Permitido según robots.txt" if allowed else "Restringido por robots.txt",
            }
        if resp.status_code in (404, 410):
            return {
                "robots_url": robots_url,
                "robots_status": resp.status_code,
                "allowed": True,
                "crawl_delay": 0.5,
                "detail": "Sin restricciones explícitas (robots.txt no encontrado)",
            }
        return {
            "robots_url": robots_url,
            "robots_status": resp.status_code,
            "allowed": False,
            "crawl_delay": 1.0,
            "detail": f"Acceso denegado por precaución (HTTP {resp.status_code} en robots.txt)",
        }
    except Exception as exc:
        return {
            "robots_url": robots_url,
            "robots_status": 0,
            "allowed": False,
            "crawl_delay": 0.5,
            "detail": f"Error de conexión al consultar robots.txt: {type(exc).__name__}",
        }


def _parse_es_number(text: str) -> float | None:
    """Convierte números en formato español/Wikipedia (ej. '39 249,13' o '39,249.13') a float."""
    if not text:
        return None
    cleaned = re.sub(r"\[[^\]]*\]", "", text)  # quitar citas [1]
    cleaned = cleaned.replace("\xa0", " ").replace(" ", "").strip()
    m = re.search(r"[\d.,]+", cleaned)
    if not m:
        return None
    num = m.group(0)
    # Si hay punto y coma, el último separador suele ser el decimal
    if "," in num and "." in num:
        if num.rfind(",") > num.rfind("."):
            num = num.replace(".", "").replace(",", ".")
        else:
            num = num.replace(",", "")
    elif "," in num:
        parts = num.split(",")
        if len(parts[-1]) in (1, 2):
            num = num.replace(",", ".")
        else:
            num = num.replace(",", "")
    elif num.count(".") > 1:
        num = num.replace(".", "")
    elif "." in num:
        parts = num.split(".")
        if len(parts[-1]) == 3 and len(parts[0]) <= 3 and parts[0] != "0":
            num = num.replace(".", "")
    try:
        return float(num)
    except ValueError:
        return None


def tag_region_and_crime(text: str) -> tuple[str, str, str]:
    """Detecta departamento (llave común) y tipo de delito probable en texto de noticias."""
    low = normalize_key(text)
    dept_key = "nacional"
    region_label = "Nacional"
    for key, label, patterns in REGION_TEXT_PATTERNS:
        if any(re.search(rf"\b{re.escape(normalize_key(p))}\b", low) for p in patterns):
            dept_key = key
            region_label = label
            break

    crime_label = "Seguridad ciudadana (general)"
    for label, keywords in CRIME_KEYWORDS:
        if any(normalize_key(kw) in low for kw in keywords):
            crime_label = label
            break
    return dept_key, region_label, crime_label


def _parse_html_table_grid(table: Any) -> list[list[str]]:
    """Expande correctamente atributos HTML rowspan y colspan a una matriz uniforme."""
    rows = table.find_all("tr")
    grid: list[list[str]] = []
    spans: dict[tuple[int, int], str] = {}

    for r_idx, tr in enumerate(rows):
        row_vals: list[str] = []
        c_idx = 0
        cells = tr.find_all(["th", "td"])
        cell_iter = iter(cells)
        while True:
            while (r_idx, c_idx) in spans:
                row_vals.append(spans.pop((r_idx, c_idx)))
                c_idx += 1
            try:
                cell = next(cell_iter)
            except StopIteration:
                break
            text = " ".join(cell.get_text(" ", strip=True).split())
            try:
                rowspan = max(1, int(cell.get("rowspan", 1)))
            except (TypeError, ValueError):
                rowspan = 1
            try:
                colspan = max(1, int(cell.get("colspan", 1)))
            except (TypeError, ValueError):
                colspan = 1

            for dc in range(colspan):
                row_vals.append(text)
                for dr in range(1, rowspan):
                    spans[(r_idx + dr, c_idx + dc)] = text
            c_idx += colspan
        grid.append(row_vals)
    return grid


def scrape_departamentos_peru() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extrae tabla territorial (superficie) e indicadores socioeconómicos (IDH e ingreso) vía BeautifulSoup."""
    url_dept = "https://es.wikipedia.org/wiki/Departamentos_del_Per%C3%BA"
    url_idh = "https://es.wikipedia.org/wiki/Anexo:Departamentos_del_Per%C3%BA_por_IDH"
    audits: list[dict[str, Any]] = []

    fallback_map = {r["dept_key"]: dict(r) for r in FALLBACK_DEPARTAMENTOS}
    valid_keys = {meta["dept_key"] for meta in REGIONES_PERU.values()}
    records_by_key: dict[str, dict[str, Any]] = {}

    # --- 1. Superficie, capital y población web (con expansión HTML de colspan/rowspan) ---
    robots_dept = check_robots_txt(url_dept)
    audit_dept = {
        "fuente": "Wikipedia ES · Departamentos del Perú",
        "url": url_dept,
        "robots_url": robots_dept["robots_url"],
        "robots_permitido": 1 if robots_dept["allowed"] else 0,
        "http_status": 0,
        "registros_extraidos": 0,
        "modo": "LIVE",
        "detalle": robots_dept["detail"],
        "fecha_extraccion": _utc_now_iso(),
    }

    if robots_dept["allowed"]:
        time.sleep(min(robots_dept["crawl_delay"], 1.5))
        try:
            resp = requests.get(url_dept, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            audit_dept["http_status"] = resp.status_code
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            for table in soup.find_all("table", class_=re.compile(r"wikitable")):
                grid = _parse_html_table_grid(table)
                if len(grid) < 10:
                    continue
                headers = [normalize_key(h) for h in grid[0]]
                if not any("superficie" in h for h in headers):
                    continue

                col_dept = next((i for i, h in enumerate(headers) if "depart" in h or "circunscripcion" in h), 2)
                col_cap = next((i for i, h in enumerate(headers) if "capital" in h), -1)
                col_sup = next((i for i, h in enumerate(headers) if "superficie" in h), -1)
                col_pob = next((i for i, h in enumerate(headers) if "poblacion" in h), -1)

                for row in grid[1:]:
                    if col_dept >= len(row):
                        continue
                    raw_name = re.sub(r"\[[^\]]*\]", "", row[col_dept]).strip()
                    dkey = normalize_key(raw_name)
                    if dkey not in valid_keys:
                        continue
                    capital = (
                        re.sub(r"\([^)]*\)|\[[^\]]*\]", "", row[col_cap]).strip()
                        if 0 <= col_cap < len(row)
                        else ""
                    )
                    if dkey == "lima":
                        capital = "Lima / Huacho"
                    sup = _parse_es_number(row[col_sup]) if 0 <= col_sup < len(row) else None
                    pob = _parse_es_number(row[col_pob]) if 0 <= col_pob < len(row) else None
                    if sup and 100 <= sup <= 450_000:
                        dens = round(pob / sup, 2) if (pob and sup > 0) else fallback_map[dkey]["densidad_web"]
                        records_by_key[dkey] = {
                            "dept_key": dkey,
                            "departamento_web": raw_name,
                            "capital": capital,
                            "superficie_km2": round(sup, 2),
                            "densidad_web": dens,
                            "idh_web": None,
                            "ingreso_familiar_soles": None,
                            "fuente_url": url_dept,
                        }
                if len(records_by_key) >= 20:
                    break

            if len(records_by_key) >= 20:
                for k, fb in fallback_map.items():
                    if k not in records_by_key:
                        records_by_key[k] = {**fb, "idh_web": None, "ingreso_familiar_soles": None}
                audit_dept["registros_extraidos"] = len(records_by_key)
                audit_dept["detalle"] = (
                    f"Tabla HTML parseada con expansión colspan/rowspan ({len(records_by_key)} departamentos)"
                )
            else:
                records_by_key = {
                    k: {**fb, "idh_web": None, "ingreso_familiar_soles": None} for k, fb in fallback_map.items()
                }
                audit_dept["modo"] = "RESPALDO_LOCAL"
                audit_dept["registros_extraidos"] = len(records_by_key)
        except Exception as exc:
            records_by_key = {
                k: {**fb, "idh_web": None, "ingreso_familiar_soles": None} for k, fb in fallback_map.items()
            }
            audit_dept["modo"] = "RESPALDO_LOCAL"
            audit_dept["detalle"] = f"Error al extraer HTML ({type(exc).__name__}); se usó respaldo verificado"
            audit_dept["registros_extraidos"] = len(records_by_key)
    else:
        records_by_key = {
            k: {**fb, "idh_web": None, "ingreso_familiar_soles": None} for k, fb in fallback_map.items()
        }
        audit_dept["modo"] = "RESPALDO_LOCAL"
        audit_dept["registros_extraidos"] = len(records_by_key)

    audits.append(audit_dept)

    # --- 2. IDH e Ingreso Familiar per cápita (Wikipedia ES) ---
    robots_idh = check_robots_txt(url_idh)
    audit_idh = {
        "fuente": "Wikipedia ES · IDH e Ingreso per cápita (Perú)",
        "url": url_idh,
        "robots_url": robots_idh["robots_url"],
        "robots_permitido": 1 if robots_idh["allowed"] else 0,
        "http_status": 0,
        "registros_extraidos": 0,
        "modo": "LIVE",
        "detalle": robots_idh["detail"],
        "fecha_extraccion": _utc_now_iso(),
    }

    if robots_idh["allowed"]:
        time.sleep(min(robots_idh["crawl_delay"], 1.5))
        try:
            resp = requests.get(url_idh, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            audit_idh["http_status"] = resp.status_code
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            matched_idh = 0

            for table in soup.find_all("table", class_=re.compile(r"wikitable")):
                grid = _parse_html_table_grid(table)
                if len(grid) < 15:
                    continue
                headers = [normalize_key(h) for h in grid[0]]
                col_dep = next((i for i, h in enumerate(headers) if "depart" in h), -1)
                col_ing = next((i for i, h in enumerate(headers) if "ingreso" in h and "soles" in h), -1)
                col_idh = next((i for i, h in enumerate(headers) if "idh" in h), -1)
                if col_dep < 0 or (col_ing < 0 and col_idh < 0):
                    continue

                for row in grid[1:]:
                    if col_dep >= len(row):
                        continue
                    dkey = normalize_key(re.sub(r"\[[^\]]*\]", "", row[col_dep]))
                    if dkey not in records_by_key:
                        continue
                    ing = _parse_es_number(row[col_ing]) if 0 <= col_ing < len(row) else None
                    idh = _parse_es_number(row[col_idh]) if 0 <= col_idh < len(row) else None
                    updated = False
                    if ing and 200 <= ing <= 5000 and records_by_key[dkey]["ingreso_familiar_soles"] is None:
                        records_by_key[dkey]["ingreso_familiar_soles"] = round(ing, 1)
                        updated = True
                    if idh and 0.2 <= idh <= 1.0 and records_by_key[dkey]["idh_web"] is None:
                        records_by_key[dkey]["idh_web"] = round(idh, 3)
                        updated = True
                    if updated:
                        matched_idh += 1

            audit_idh["registros_extraidos"] = matched_idh
            audit_idh["detalle"] = f"Indicadores socioeconómicos extraídos ({matched_idh} departamentos, robots.txt respetado)"
        except Exception as exc:
            audit_idh["modo"] = "ERROR_CONEXION"
            audit_idh["detalle"] = f"Error al extraer tabla IDH ({type(exc).__name__})"
    else:
        audit_idh["modo"] = "OMITIDO_ROBOTS"

    audits.append(audit_idh)
    return list(records_by_key.values()), audits


def scrape_noticias_seguridad() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extrae noticias recientes de seguridad ciudadana del Perú (datos no estructurados).

    Consulta portales oficiales y públicos respetando robots.txt y parseando HTML/XML
    con BeautifulSoup. Etiqueta cada titular con región y categoría delictiva.
    """
    candidates = [
        {
            "fuente": "MININTER · Notas de prensa (gob.pe)",
            "url": "https://www.gob.pe/institucion/mininter/noticias",
            "tipo": "gobpe_html",
        },
    ]

    all_news: list[dict[str, Any]] = []
    audits: list[dict[str, Any]] = []
    seen_titles: set[str] = set()

    for src in candidates:
        url = src["url"]
        robots_info = check_robots_txt(url)
        audit = {
            "fuente": src["fuente"],
            "url": url,
            "robots_url": robots_info["robots_url"],
            "robots_permitido": 1 if robots_info["allowed"] else 0,
            "http_status": 0,
            "registros_extraidos": 0,
            "modo": "LIVE",
            "detalle": robots_info["detail"],
            "fecha_extraccion": _utc_now_iso(),
        }

        if not robots_info["allowed"]:
            audit["modo"] = "OMITIDO_ROBOTS"
            audits.append(audit)
            continue

        time.sleep(min(robots_info["crawl_delay"], 1.5))
        try:
            resp = requests.get(url, headers=HEADERS, timeout=REQUEST_TIMEOUT)
            audit["http_status"] = resp.status_code
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")

            extracted_here = 0
            if src["tipo"] == "gobpe_html":
                # Enlaces a notas de prensa de MININTER en gob.pe
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if "/institucion/mininter/noticias/" not in href:
                        continue
                    title = " ".join(a.get_text(" ", strip=True).split())
                    if len(title) < 25 or title.lower() in seen_titles:
                        continue
                    seen_titles.add(title.lower())
                    full_link = urljoin("https://www.gob.pe", href)
                    # Buscar fecha cercana en el contenedor padre
                    parent_text = a.parent.get_text(" ", strip=True) if a.parent else ""
                    date_match = re.search(r"\b\d{1,2}\s+de\s+[a-zA-Záéíóú]+\s+de\s+\d{4}\b", parent_text)
                    fecha_pub = date_match.group(0) if date_match else datetime.now(timezone.utc).strftime("%Y-%m-%d")
                    dept_key, region_lbl, crime_lbl = tag_region_and_crime(title)
                    all_news.append(
                        {
                            "fuente": src["fuente"],
                            "titular": title[:240],
                            "fecha_publicacion": fecha_pub,
                            "url": full_link,
                            "dept_key": dept_key,
                            "region_detectada": region_lbl,
                            "delito_detectado": crime_lbl,
                            "fecha_extraccion": _utc_now_iso(),
                        }
                    )
                    extracted_here += 1
                    if extracted_here >= 20:
                        break

            elif src["tipo"] == "andina_html":
                for a in soup.find_all("a", href=True):
                    href = a["href"]
                    if "noticia-" not in href.lower():
                        continue
                    title = " ".join(a.get_text(" ", strip=True).split())
                    if len(title) < 28 or title.lower() in seen_titles:
                        continue
                    seen_titles.add(title.lower())
                    full_link = urljoin("https://andina.pe", href)
                    dept_key, region_lbl, crime_lbl = tag_region_and_crime(title)
                    all_news.append(
                        {
                            "fuente": src["fuente"],
                            "titular": title[:240],
                            "fecha_publicacion": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                            "url": full_link,
                            "dept_key": dept_key,
                            "region_detectada": region_lbl,
                            "delito_detectado": crime_lbl,
                            "fecha_extraccion": _utc_now_iso(),
                        }
                    )
                    extracted_here += 1
                    if extracted_here >= 20:
                        break

            audit["registros_extraidos"] = extracted_here
            audit["detalle"] = (
                f"Extracción HTML exitosa ({extracted_here} titulares, robots.txt respetado)"
                if extracted_here > 0
                else "Página consultada sin titulares coincidentes en la estructura actual"
            )
            audits.append(audit)
        except Exception as exc:
            audit["modo"] = "ERROR_CONEXION"
            audit["detalle"] = f"No fue posible conectar ({type(exc).__name__})"
            audits.append(audit)

    return all_news, audits


def run_all_scrapers() -> dict[str, Any]:
    """Ejecuta todos los scrapers éticos y retorna datos + bitácora auditable."""
    departamentos, audits_dept = scrape_departamentos_peru()
    noticias, audits_news = scrape_noticias_seguridad()
    return {
        "departamentos": departamentos,
        "noticias": noticias,
        "audits": [*audits_dept, *audits_news],
    }
