"""Pipeline ETL y Repositorio Híbrido en SQLite para Seguridad Ciudadana del Perú.

Combina:
1. Datos Abiertos estructurados (CSV oficial MININTER / ONSC · 156,253 registros).
2. Diccionario de códigos policiales/MININTER y catálogo territorial UBIGEO.
3. Datos extraídos mediante Web Scraping ético (contexto departamental + noticias).

Consolida todo en `data/seguridad_peru.db` con índices optimizados y vistas SQL
de integración por llave común (`dept_key` / `region_code`).
"""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

from src.dictionaries import (
    AMBITOS,
    INDICADORES,
    REGIONES_PERU,
    region_name_from_code,
    ubigeo_to_region_code,
)
from src.scraper import run_all_scrapers

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "seguridad_peru.db"
CSV_DEFAULT_PATH = (
    PROJECT_ROOT / "DataSet_Indicadores para Planes de Acción de Seguridad Ciudadana_Octubre 2026.csv"
)


def _create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        DROP VIEW IF EXISTS vw_seguridad_integrada;
        DROP VIEW IF EXISTS vw_delitos_regionales;
        DROP TABLE IF EXISTS hechos_seguridad;
        DROP TABLE IF EXISTS dim_regiones;
        DROP TABLE IF EXISTS dim_indicadores;
        DROP TABLE IF EXISTS web_contexto_regional;
        DROP TABLE IF EXISTS web_noticias_seguridad;
        DROP TABLE IF EXISTS scraping_audit_log;

        CREATE TABLE dim_regiones (
            region_code INTEGER PRIMARY KEY,
            region_nombre TEXT NOT NULL,
            dept_inei TEXT NOT NULL,
            dept_key TEXT NOT NULL,
            geojson_name TEXT NOT NULL,
            macrorregion TEXT NOT NULL,
            lat REAL NOT NULL,
            lon REAL NOT NULL
        );

        CREATE TABLE dim_indicadores (
            indicador_code INTEGER PRIMARY KEY,
            nombre_corto TEXT NOT NULL,
            descripcion TEXT NOT NULL,
            grupo TEXT NOT NULL,
            unidad TEXT NOT NULL,
            es_delito_sidpol INTEGER NOT NULL,
            fuente_oficial TEXT NOT NULL,
            color TEXT NOT NULL
        );

        CREATE TABLE hechos_seguridad (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            anio INTEGER NOT NULL,
            ambito INTEGER NOT NULL,
            ambito_nombre TEXT NOT NULL,
            ubigeo_dash INTEGER NOT NULL,
            region_code INTEGER NOT NULL,
            region_nombre TEXT NOT NULL,
            dept_key TEXT NOT NULL,
            indicador_code INTEGER NOT NULL,
            valores REAL NOT NULL,
            valores_2 REAL,
            poblacion_proyectada REAL,
            tasa_100k REAL,
            tasa_1k REAL,
            fuente TEXT NOT NULL,
            clasif INTEGER
        );

        CREATE TABLE web_contexto_regional (
            dept_key TEXT PRIMARY KEY,
            departamento_web TEXT NOT NULL,
            capital TEXT,
            superficie_km2 REAL,
            densidad_web REAL,
            idh_web REAL,
            ingreso_familiar_soles REAL,
            fuente_url TEXT
        );

        CREATE TABLE web_noticias_seguridad (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fuente TEXT NOT NULL,
            titular TEXT NOT NULL,
            fecha_publicacion TEXT,
            url TEXT,
            dept_key TEXT NOT NULL,
            region_detectada TEXT NOT NULL,
            delito_detectado TEXT NOT NULL,
            fecha_extraccion TEXT NOT NULL
        );

        CREATE TABLE scraping_audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fuente TEXT NOT NULL,
            url TEXT NOT NULL,
            robots_url TEXT,
            robots_permitido INTEGER NOT NULL,
            http_status INTEGER,
            registros_extraidos INTEGER NOT NULL,
            modo TEXT NOT NULL,
            detalle TEXT,
            fecha_extraccion TEXT NOT NULL
        );
        """
    )
    conn.commit()


def _create_indexes_and_views(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        CREATE UNIQUE INDEX idx_hechos_unique_key ON hechos_seguridad (anio, ambito, ubigeo_dash, indicador_code, fuente);
        CREATE INDEX idx_hechos_anio_amb_ind ON hechos_seguridad (anio, ambito, indicador_code);
        CREATE INDEX idx_hechos_region ON hechos_seguridad (region_code, anio);
        CREATE INDEX idx_hechos_dept_key ON hechos_seguridad (dept_key);
        CREATE INDEX idx_noticias_dept ON web_noticias_seguridad (dept_key);

        -- Vista SQL integrada: Datos Abiertos (MININTER) + Diccionario + Web Scraping (llave dept_key)
        CREATE VIEW vw_seguridad_integrada AS
        SELECT
            h.anio,
            h.ambito,
            h.ambito_nombre,
            h.ubigeo_dash,
            h.region_code,
            h.region_nombre,
            r.macrorregion,
            r.geojson_name,
            r.lat,
            r.lon,
            h.dept_key,
            h.indicador_code,
            i.nombre_corto AS indicador_nombre,
            i.descripcion AS indicador_descripcion,
            i.grupo AS indicador_grupo,
            i.unidad AS indicador_unidad,
            i.es_delito_sidpol,
            i.color AS indicador_color,
            h.valores,
            h.valores_2,
            h.poblacion_proyectada,
            h.tasa_100k,
            h.tasa_1k,
            h.fuente,
            w.capital,
            w.superficie_km2,
            w.idh_web,
            w.ingreso_familiar_soles,
            CASE
                WHEN w.superficie_km2 IS NOT NULL AND w.superficie_km2 > 0 AND h.poblacion_proyectada > 0
                THEN ROUND(h.poblacion_proyectada / w.superficie_km2, 2)
                ELSE w.densidad_web
            END AS densidad_poblacional_km2
        FROM hechos_seguridad h
        INNER JOIN dim_indicadores i ON h.indicador_code = i.indicador_code
        LEFT JOIN dim_regiones r ON h.region_code = r.region_code
        LEFT JOIN web_contexto_regional w ON h.dept_key = w.dept_key;

        -- Vista optimizada para delitos SIDPOL a nivel regional (AMBITO = 1)
        CREATE VIEW vw_delitos_regionales AS
        SELECT *
        FROM vw_seguridad_integrada
        WHERE ambito = 1 AND es_delito_sidpol = 1;
        """
    )
    conn.commit()


def build_database(csv_path: Path | None = None, db_path: Path | None = None, run_scraping: bool = True) -> dict:
    """Ejecuta el pipeline completo ETL + Web Scraping y construye el repositorio SQLite."""
    csv_file = Path(csv_path) if csv_path else CSV_DEFAULT_PATH
    target_db = Path(db_path) if db_path else DB_PATH
    target_db.parent.mkdir(parents=True, exist_ok=True)

    if not csv_file.exists():
        raise FileNotFoundError(f"No se encontró el archivo CSV en: {csv_file}")

    # 1. Leer y limpiar CSV oficial
    df = pd.read_csv(csv_file, encoding="utf-8-sig")
    df.columns = [c.strip().upper() for c in df.columns]

    df["ANIO"] = pd.to_numeric(df["ANIO"], errors="coerce").astype("Int64")
    df["AMBITO"] = pd.to_numeric(df["AMBITO"], errors="coerce").astype("Int64")
    df["UBIGEO_DASH"] = pd.to_numeric(df["UBIGEO_DASH"], errors="coerce").astype("Int64")
    df["INDICADOR"] = pd.to_numeric(df["INDICADOR"], errors="coerce").astype("Int64")
    df["VALORES"] = pd.to_numeric(df["VALORES"], errors="coerce")
    df["VALORES_2"] = pd.to_numeric(df["VALORES_2"], errors="coerce")
    df["POBLACION_PROYECTADA"] = pd.to_numeric(df["POBLACION_PROYECTADA"], errors="coerce")
    df["CLASIF"] = pd.to_numeric(df["CLASIF"], errors="coerce").fillna(0).astype(int)
    df["FUENTE"] = df["FUENTE"].fillna("DESCONOCIDA").astype(str).str.strip()

    # Eliminar filas sin campos clave válidos y duplicados exactos de llave analítica
    df = df.dropna(subset=["ANIO", "AMBITO", "UBIGEO_DASH", "INDICADOR", "VALORES"]).copy()
    df["ANIO"] = df["ANIO"].astype(int)
    df["AMBITO"] = df["AMBITO"].astype(int)
    df["UBIGEO_DASH"] = df["UBIGEO_DASH"].astype(int)
    df["INDICADOR"] = df["INDICADOR"].astype(int)
    df = df.drop_duplicates(subset=["ANIO", "AMBITO", "UBIGEO_DASH", "INDICADOR", "FUENTE"], keep="last").copy()

    # Decodificación territorial vectorizada / rápida
    df["ambito_nombre"] = df["AMBITO"].map(AMBITOS).fillna("Otro")
    df["region_code"] = [
        ubigeo_to_region_code(a, u) for a, u in zip(df["AMBITO"].to_numpy(), df["UBIGEO_DASH"].to_numpy())
    ]
    df["region_nombre"] = [region_name_from_code(rc) for rc in df["region_code"].to_numpy()]
    dept_key_map = {rc: meta["dept_key"] for rc, meta in REGIONES_PERU.items()}
    dept_key_map[0] = "nacional"
    df["dept_key"] = df["region_code"].map(dept_key_map).fillna("nacional")

    # Tasas estandarizadas por población (para conteos)
    pop = df["POBLACION_PROYECTADA"].replace(0, np.nan)
    is_count = df["INDICADOR"].isin([1, 2, 3, 4, 5, 6, 7, 8, 9, 30, 31, 80, 101, 102, 103, 107, 113, 201, 202])
    df["tasa_100k"] = np.where(is_count & pop.notna(), (df["VALORES"] / pop) * 100_000.0, np.nan)
    df["tasa_1k"] = np.where(is_count & pop.notna(), (df["VALORES"] / pop) * 1_000.0, np.nan)

    # Preparar tabla de hechos final
    hechos = pd.DataFrame(
        {
            "anio": df["ANIO"],
            "ambito": df["AMBITO"],
            "ambito_nombre": df["ambito_nombre"],
            "ubigeo_dash": df["UBIGEO_DASH"],
            "region_code": df["region_code"],
            "region_nombre": df["region_nombre"],
            "dept_key": df["dept_key"],
            "indicador_code": df["INDICADOR"],
            "valores": df["VALORES"].round(6),
            "valores_2": df["VALORES_2"].round(6),
            "poblacion_proyectada": df["POBLACION_PROYECTADA"],
            "tasa_100k": df["tasa_100k"].round(4),
            "tasa_1k": df["tasa_1k"].round(4),
            "fuente": df["FUENTE"],
            "clasif": df["CLASIF"],
        }
    )

    # 2. Dimensiones (diccionario completo)
    dim_regiones = pd.DataFrame(
        [
            {
                "region_code": rc,
                "region_nombre": m["nombre"],
                "dept_inei": m["dept_inei"],
                "dept_key": m["dept_key"],
                "geojson_name": m["geojson_name"],
                "macrorregion": m["macrorregion"],
                "lat": m["lat"],
                "lon": m["lon"],
            }
            for rc, m in REGIONES_PERU.items()
        ]
    )

    # Asegurar que todos los códigos del CSV estén en dim_indicadores
    ind_rows = []
    all_codes = sorted(set(INDICADORES.keys()) | set(df["INDICADOR"].unique().tolist()))
    for code in all_codes:
        m = INDICADORES.get(
            code,
            {
                "nombre_corto": f"Indicador {code}",
                "descripcion": f"Indicador oficial MININTER código {code}.",
                "grupo": "Otros indicadores",
                "unidad": "Valor",
                "es_delito_sidpol": False,
                "fuente_oficial": "MININTER",
                "color": "#64748B",
            },
        )
        ind_rows.append(
            {
                "indicador_code": code,
                "nombre_corto": m["nombre_corto"],
                "descripcion": m["descripcion"],
                "grupo": m["grupo"],
                "unidad": m["unidad"],
                "es_delito_sidpol": 1 if m["es_delito_sidpol"] else 0,
                "fuente_oficial": m["fuente_oficial"],
                "color": m["color"],
            }
        )
    dim_indicadores = pd.DataFrame(ind_rows)

    # 3. Web Scraping ético
    scraped = run_all_scrapers() if run_scraping else {"departamentos": [], "noticias": [], "audits": []}
    df_web_ctx = pd.DataFrame(scraped["departamentos"])
    df_web_news = pd.DataFrame(scraped["noticias"])
    df_audit = pd.DataFrame(scraped["audits"])

    # 4. Escribir en SQLite
    conn = sqlite3.connect(target_db)
    try:
        _create_schema(conn)
        dim_regiones.to_sql("dim_regiones", conn, if_exists="append", index=False)
        dim_indicadores.to_sql("dim_indicadores", conn, if_exists="append", index=False)
        hechos.to_sql("hechos_seguridad", conn, if_exists="append", index=False, chunksize=10_000)
        if not df_web_ctx.empty:
            df_web_ctx.to_sql("web_contexto_regional", conn, if_exists="append", index=False)
        if not df_web_news.empty:
            df_web_news.to_sql("web_noticias_seguridad", conn, if_exists="append", index=False)
        if not df_audit.empty:
            df_audit.to_sql("scraping_audit_log", conn, if_exists="append", index=False)
        _create_indexes_and_views(conn)
    finally:
        conn.close()

    return {
        "db_path": str(target_db),
        "hechos_rows": len(hechos),
        "regiones": len(dim_regiones),
        "indicadores": len(dim_indicadores),
        "web_contexto_rows": len(df_web_ctx),
        "web_noticias_rows": len(df_web_news),
        "audits": scraped["audits"],
    }


def refresh_web_scraping_only(db_path: Path | None = None) -> dict:
    """Actualiza únicamente las tablas de Web Scraping sin reconstruir los 156k registros del CSV."""
    target_db = Path(db_path) if db_path else DB_PATH
    scraped = run_all_scrapers()
    conn = sqlite3.connect(target_db)
    try:
        cur = conn.cursor()
        cur.execute("DELETE FROM web_contexto_regional")
        cur.execute("DELETE FROM web_noticias_seguridad")
        if scraped["departamentos"]:
            pd.DataFrame(scraped["departamentos"]).to_sql(
                "web_contexto_regional", conn, if_exists="append", index=False
            )
        if scraped["noticias"]:
            pd.DataFrame(scraped["noticias"]).to_sql(
                "web_noticias_seguridad", conn, if_exists="append", index=False
            )
        if scraped["audits"]:
            pd.DataFrame(scraped["audits"]).to_sql(
                "scraping_audit_log", conn, if_exists="append", index=False
            )
        conn.commit()
    finally:
        conn.close()
    return {
        "web_contexto_rows": len(scraped["departamentos"]),
        "web_noticias_rows": len(scraped["noticias"]),
        "audits": scraped["audits"],
    }


if __name__ == "__main__":
    summary = build_database()
    print("Base de datos SQLite construida exitosamente:")
    for k, v in summary.items():
        if k != "audits":
            print(f"  {k}: {v}")
    print("Auditoría de Web Scraping:")
    for a in summary["audits"]:
        print(f"  - {a['fuente']} | modo={a['modo']} | robots={a['robots_permitido']} | rows={a['registros_extraidos']} | {a['detalle']}")
