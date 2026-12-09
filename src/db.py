"""Capa de acceso a datos SQLite con consultas parametrizadas."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

from src.etl import DB_PATH


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    target = Path(db_path) if db_path else DB_PATH
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def query_df(sql: str, params: tuple[Any, ...] = (), db_path: Path | None = None) -> pd.DataFrame:
    """Ejecuta una consulta SQL parametrizada y retorna un DataFrame."""
    conn = get_connection(db_path)
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()


def get_available_years_sidpol(db_path: Path | None = None) -> list[int]:
    df = query_df(
        "SELECT DISTINCT anio FROM hechos_seguridad WHERE ambito = 1 AND indicador_code BETWEEN 1 AND 9 ORDER BY anio",
        db_path=db_path,
    )
    return [int(x) for x in df["anio"].tolist()]


def get_regions_catalog(db_path: Path | None = None) -> pd.DataFrame:
    return query_df(
        """
        SELECT r.*, w.capital, w.superficie_km2, w.densidad_web, w.idh_web, w.ingreso_familiar_soles, w.fuente_url
        FROM dim_regiones r
        LEFT JOIN web_contexto_regional w ON r.dept_key = w.dept_key
        ORDER BY r.region_nombre
        """,
        db_path=db_path,
    )


def get_indicators_catalog(db_path: Path | None = None) -> pd.DataFrame:
    return query_df(
        """
        SELECT i.*,
               COUNT(h.id) AS total_registros,
               MIN(h.anio) AS anio_min,
               MAX(h.anio) AS anio_max
        FROM dim_indicadores i
        LEFT JOIN hechos_seguridad h ON i.indicador_code = h.indicador_code
        GROUP BY i.indicador_code
        ORDER BY i.indicador_code
        """,
        db_path=db_path,
    )


def get_regional_sidpol(db_path: Path | None = None) -> pd.DataFrame:
    """Retorna todos los delitos SIDPOL a nivel regional (AMBITO=1) integrados con contexto web."""
    return query_df(
        """
        SELECT anio, region_code, region_nombre, macrorregion, geojson_name, lat, lon, dept_key,
               indicador_code, indicador_nombre, indicador_color,
               valores, valores_2, poblacion_proyectada, tasa_100k, tasa_1k,
               capital, superficie_km2, idh_web, ingreso_familiar_soles, densidad_poblacional_km2
        FROM vw_delitos_regionales
        ORDER BY anio, region_nombre, indicador_code
        """,
        db_path=db_path,
    )


def get_regional_indicators_by_codes(codes: list[int], db_path: Path | None = None) -> pd.DataFrame:
    if not codes:
        return pd.DataFrame()
    placeholders = ",".join("?" for _ in codes)
    sql = f"""
        SELECT anio, ambito, region_code, region_nombre, macrorregion, geojson_name, dept_key,
               indicador_code, indicador_nombre, indicador_grupo, indicador_unidad, indicador_color,
               valores, valores_2, poblacion_proyectada, tasa_100k, tasa_1k, fuente,
               capital, superficie_km2, densidad_poblacional_km2
        FROM vw_seguridad_integrada
        WHERE ambito IN (0, 1) AND indicador_code IN ({placeholders})
        ORDER BY anio, region_nombre, indicador_code
    """
    return query_df(sql, tuple(codes), db_path=db_path)


def get_subregional_summary(region_code: int, anio: int, db_path: Path | None = None) -> pd.DataFrame:
    """Desglose provincial y distrital (AMBITO 2 y 3) para una región y año."""
    return query_df(
        """
        SELECT h.ambito, h.ambito_nombre, h.ubigeo_dash,
               i.nombre_corto AS indicador_nombre,
               h.valores, h.poblacion_proyectada, h.tasa_100k
        FROM hechos_seguridad h
        INNER JOIN dim_indicadores i ON h.indicador_code = i.indicador_code
        WHERE h.region_code = ? AND h.anio = ? AND h.ambito IN (2, 3) AND i.es_delito_sidpol = 1
        ORDER BY h.valores DESC
        LIMIT 200
        """,
        (int(region_code), int(anio)),
        db_path=db_path,
    )


def get_web_news(dept_key: str | None = None, db_path: Path | None = None) -> pd.DataFrame:
    if dept_key and dept_key != "todas":
        return query_df(
            """
            SELECT fuente, titular, fecha_publicacion, url, dept_key, region_detectada, delito_detectado, fecha_extraccion
            FROM web_noticias_seguridad
            WHERE dept_key = ? OR dept_key = 'nacional'
            ORDER BY CASE WHEN dept_key = ? THEN 0 ELSE 1 END, id ASC
            """,
            (dept_key, dept_key),
            db_path=db_path,
        )
    return query_df(
        """
        SELECT fuente, titular, fecha_publicacion, url, dept_key, region_detectada, delito_detectado, fecha_extraccion
        FROM web_noticias_seguridad
        ORDER BY id ASC
        """,
        db_path=db_path,
    )


def get_scraping_audit_log(db_path: Path | None = None) -> pd.DataFrame:
    return query_df(
        """
        SELECT id, fuente, url, robots_url, robots_permitido, http_status,
               registros_extraidos, modo, detalle, fecha_extraccion
        FROM scraping_audit_log
        ORDER BY id DESC
        """,
        db_path=db_path,
    )


def get_table_stats(db_path: Path | None = None) -> list[dict[str, Any]]:
    tables = [
        ("hechos_seguridad", "Datos Abiertos MININTER / ONSC (CSV decodificado)"),
        ("dim_indicadores", "Diccionario oficial de códigos policiales e indicadores"),
        ("dim_regiones", "Catálogo territorial UBIGEO de las 26 regiones del Perú"),
        ("web_contexto_regional", "Web Scraping HTML: superficie, capital y densidad por departamento"),
        ("web_noticias_seguridad", "Web Scraping HTML: noticias recientes etiquetadas por región y delito"),
        ("scraping_audit_log", "Bitácora de ética y verificación de robots.txt"),
    ]
    conn = get_connection(db_path)
    out = []
    try:
        cur = conn.cursor()
        for tname, desc in tables:
            cur.execute(f"SELECT COUNT(*) FROM {tname}")
            count = int(cur.fetchone()[0])
            out.append({"Tabla SQLite": tname, "Registros": count, "Descripción": desc})
    finally:
        conn.close()
    return out
