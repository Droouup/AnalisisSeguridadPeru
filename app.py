"""Seguridad en el Perú — Observatorio Académico (Dashboard Interactivo Streamlit).

Sistema de Inteligencia de Datos Integrado:
- Datos Abiertos Oficiales: MININTER / SIDPOL / ENAPRES / ENDES / CEIC / SISEVE / RENAMU / SIUP
- Web Scraping Ético: contexto territorial/económico (Wikipedia ES) y noticias recientes (MININTER gob.pe)
- Modelado Analítico: Índice Compuesto de Riesgo + Clustering K-Means + Pronóstico Ridge 2026-2027
"""

from __future__ import annotations

import html
from typing import Any

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.db import (
    get_available_years_sidpol,
    get_indicators_catalog,
    get_regional_indicators_by_codes,
    get_regional_sidpol,
    get_regions_catalog,
    get_scraping_audit_log,
    get_subregional_summary,
    get_table_stats,
    get_web_news,
)
from src.dictionaries import INDICADORES, SIDPOL_DELITO_CODES
from src.etl import DB_PATH, build_database, refresh_web_scraping_only
from src.model import compute_regional_risk_model, forecast_crime_series
from src.peru_map import build_peru_detailed_map, build_peru_summary_map

st.set_page_config(
    page_title="Seguridad en el Perú · Observatorio Académico",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Utilidades de renderizado HTML seguro (sin sangría para evitar bloques <pre>)
# ---------------------------------------------------------------------------
def render_html(markup: str, placeholder: Any | None = None) -> None:
    """Elimina sangría de cada línea para que Markdown nunca convierta HTML en bloque de código."""
    compact = "\n".join(line.strip() for line in markup.splitlines() if line.strip())
    if placeholder is not None:
        placeholder.markdown(compact, unsafe_allow_html=True)
    else:
        st.markdown(compact, unsafe_allow_html=True)


def esc(val: Any) -> str:
    return html.escape(str(val if val is not None else ""))


def fmt_int(val: float | int) -> str:
    return f"{int(round(val)):,}".replace(",", " ")


def fmt_pct(val: float, decimals: int = 1, signed: bool = False) -> str:
    sign = "+" if signed and val > 0 else ""
    return f"{sign}{val:.{decimals}f} %".replace(".", ",")


def safe_url(url: str) -> str:
    u = str(url or "").strip()
    if u.startswith("https://") or u.startswith("http://"):
        return html.escape(u, quote=True)
    return "#"


# ---------------------------------------------------------------------------
# CSS global (Sidebar navy legible + Tarjetas unificadas st.container(border=True))
# ---------------------------------------------------------------------------
def inject_custom_css() -> None:
    render_html(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        html, body, [class*="css"] {
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
        }

        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        header[data-testid="stHeader"] {
            background: transparent;
            height: 0.5rem;
        }

        .stApp {
            background-color: #F4F6FA;
        }

        .block-container {
            padding-top: 1.3rem !important;
            padding-bottom: 2.2rem !important;
            padding-left: 2.0rem !important;
            padding-right: 2.0rem !important;
            max-width: 1480px;
        }

        /* ---------------- TARJETAS NATIVAS UNIFICADAS (st.container(border=True)) ---------------- */
        div[data-testid="stVerticalBlockBorderWrapper"] {
            background-color: #FFFFFF !important;
            border: 1px solid #E5EAF2 !important;
            border-radius: 12px !important;
            box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04) !important;
            padding: 1.0rem 1.15rem !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] > div {
            gap: 0.45rem !important;
        }

        /* ---------------- SIDEBAR OSCURO NAVY (LETRAS BLANCAS NÍTIDAS) ---------------- */
        section[data-testid="stSidebar"],
        section[data-testid="stSidebar"] > div {
            background-color: #12233B !important;
            border-right: 1px solid #1E3352;
        }
        section[data-testid="stSidebar"] {
            width: 250px !important;
        }
        section[data-testid="stSidebar"] > div:first-child {
            padding-top: 1.2rem;
            padding-left: 0.85rem;
            padding-right: 0.85rem;
        }
        /* Forzar texto blanco legible en TODOS los elementos del sidebar */
        section[data-testid="stSidebar"] *,
        section[data-testid="stSidebar"] p,
        section[data-testid="stSidebar"] span,
        section[data-testid="stSidebar"] label {
            color: #E2E8F0 !important;
        }
        section[data-testid="stSidebar"] .stRadio > label {
            display: none !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] {
            gap: 0.3rem;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label {
            background: transparent !important;
            border-radius: 8px !important;
            padding: 0.62rem 0.85rem !important;
            margin: 0 !important;
            border-left: 3px solid transparent !important;
            transition: all 0.15s ease;
            width: 100%;
            cursor: pointer;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover {
            background: rgba(255, 255, 255, 0.09) !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) {
            background: rgba(59, 130, 246, 0.28) !important;
            border-left: 3px solid #60A5FA !important;
        }
        /* Ocultar el círculo nativo del radio en sidebar */
        section[data-testid="stSidebar"] div[role="radiogroup"] > label > div:first-child {
            display: none !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label p {
            color: #CBD5E1 !important;
            font-size: 0.91rem !important;
            font-weight: 500 !important;
            margin: 0 !important;
        }
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:hover p,
        section[data-testid="stSidebar"] div[role="radiogroup"] > label:has(input:checked) p {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }

        .sidebar-brand {
            padding: 0.2rem 0.5rem 1.15rem 0.5rem;
            border-bottom: 1px solid rgba(148, 163, 184, 0.18);
            margin-bottom: 1rem;
        }
        .sidebar-shield {
            width: 34px;
            height: 34px;
            border-radius: 9px;
            background: rgba(59, 130, 246, 0.20);
            border: 1px solid rgba(96, 165, 250, 0.40);
            display: flex;
            align-items: center;
            justify-content: center;
            margin-bottom: 0.65rem;
            font-size: 1.05rem;
        }
        .sidebar-title {
            color: #FFFFFF;
            font-size: 1.15rem;
            font-weight: 700;
            line-height: 1.22;
            margin: 0;
        }
        .sidebar-sub {
            color: #94A3B8;
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            margin-top: 0.35rem;
        }
        .sidebar-footer {
            margin-top: 2.2rem;
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(148, 163, 184, 0.18);
            border-radius: 10px;
            padding: 0.85rem 0.95rem;
        }
        .sidebar-footer-title {
            color: #F1F5F9;
            font-size: 0.80rem;
            font-weight: 600;
            margin-bottom: 0.3rem;
        }
        .sidebar-footer-text {
            color: #94A3B8;
            font-size: 0.73rem;
            line-height: 1.42;
        }

        /* ---------------- ENCABEZADO Y FILTROS ---------------- */
        .top-meta-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 0.2rem;
        }
        .breadcrumb-txt {
            font-size: 0.71rem;
            font-weight: 700;
            letter-spacing: 0.07em;
            color: #64748B;
            text-transform: uppercase;
        }
        .status-pill {
            background: #EFF6FF;
            color: #2563EB;
            border: 1px solid #DBEAFE;
            border-radius: 999px;
            padding: 0.22rem 0.75rem;
            font-size: 0.70rem;
            font-weight: 700;
            letter-spacing: 0.05em;
            text-transform: uppercase;
        }
        .page-h1 {
            color: #0F172A;
            font-size: 1.70rem;
            font-weight: 800;
            letter-spacing: -0.025em;
            margin: 0.1rem 0 0.2rem 0;
            line-height: 1.2;
        }
        .page-subtitle {
            color: #64748B;
            font-size: 0.88rem;
            margin-bottom: 0.85rem;
        }

        div[data-testid="stSelectbox"] > label,
        div[data-testid="stTextInput"] > label {
            font-size: 0.74rem !important;
            font-weight: 600 !important;
            color: #475569 !important;
            margin-bottom: 0.15rem !important;
        }
        /* Selectboxes, inputs y menús desplegables con alto contraste nítido */
        div[data-testid="stSelectbox"] div[data-baseweb="select"] > div,
        div[data-testid="stTextInput"] input {
            background-color: #FFFFFF !important;
            border: 1px solid #CBD5E1 !important;
            border-radius: 8px !important;
            min-height: 38px !important;
            font-size: 0.86rem !important;
            color: #0F172A !important;
        }
        div[data-testid="stSelectbox"] div[data-baseweb="select"] *,
        div[data-testid="stSelectbox"] svg {
            color: #0F172A !important;
            fill: #475569 !important;
        }
        div[data-baseweb="popover"] ul,
        div[data-baseweb="popover"] li,
        ul[role="listbox"],
        li[role="option"] {
            background-color: #FFFFFF !important;
            color: #0F172A !important;
        }
        li[role="option"]:hover,
        li[role="option"][aria-selected="true"] {
            background-color: #EFF6FF !important;
            color: #1D4ED8 !important;
        }

        /* ---------------- TARJETAS KPI ---------------- */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E5EAF2;
            border-radius: 12px;
            padding: 1rem 1.15rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
            min-height: 122px;
        }
        .kpi-label {
            color: #64748B;
            font-size: 0.78rem;
            font-weight: 500;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            color: #0F172A;
            font-size: 1.82rem;
            font-weight: 800;
            letter-spacing: -0.03em;
            line-height: 1.12;
            margin-bottom: 0.38rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .kpi-value-sm { font-size: 1.44rem; }
        .kpi-val-red { color: #DC2626 !important; }
        .kpi-val-teal { color: #0D9488 !important; }
        .kpi-sub {
            color: #94A3B8;
            font-size: 0.73rem;
            line-height: 1.35;
        }
        .kpi-delta-blue { color: #2563EB; font-size: 0.74rem; font-weight: 600; margin-top: 0.12rem; }
        .kpi-delta-red { color: #DC2626; font-size: 0.74rem; font-weight: 600; margin-top: 0.12rem; }
        .kpi-delta-teal { color: #0D9488; font-size: 0.74rem; font-weight: 600; margin-top: 0.12rem; }

        /* ---------------- BANNER AUDIENCIA Y DECISIÓN ---------------- */
        .context-banner {
            background: #FFFFFF;
            border: 1px solid #E5EAF2;
            border-radius: 12px;
            padding: 0.85rem 1.2rem;
            margin: 0.85rem 0 1rem 0;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }
        .context-kicker {
            font-size: 0.69rem;
            font-weight: 700;
            letter-spacing: 0.07em;
            color: #64748B;
            text-transform: uppercase;
            margin-bottom: 0.25rem;
        }
        .context-line { font-size: 0.84rem; color: #334155; margin-bottom: 0.15rem; }
        .context-question { font-size: 0.85rem; font-weight: 600; color: #2563EB; }

        /* ---------------- ENCABEZADOS DENTRO DE TARJETAS ---------------- */
        .panel-header {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 0.12rem;
            gap: 0.5rem;
        }
        .panel-title {
            color: #0F172A;
            font-size: 0.96rem;
            font-weight: 700;
            line-height: 1.25;
        }
        .panel-period {
            color: #94A3B8;
            font-size: 0.75rem;
            font-weight: 600;
            white-space: nowrap;
        }
        .panel-sub {
            color: #64748B;
            font-size: 0.76rem;
            margin-bottom: 0.5rem;
        }
        .panel-foot-blue {
            color: #2563EB;
            font-size: 0.77rem;
            font-weight: 600;
            margin-top: 0.55rem;
        }
        .panel-foot-muted {
            color: #94A3B8;
            font-size: 0.73rem;
            margin-top: 0.4rem;
            display: flex;
            justify-content: space-between;
        }

        /* ---------------- BARRAS HORIZONTALES ---------------- */
        .hbar-item { margin-bottom: 0.72rem; }
        .hbar-meta {
            display: flex;
            justify-content: space-between;
            align-items: baseline;
            margin-bottom: 0.24rem;
            gap: 0.4rem;
        }
        .hbar-name {
            color: #1E293B;
            font-size: 0.80rem;
            font-weight: 600;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .hbar-num { color: #64748B; font-size: 0.76rem; font-weight: 500; white-space: nowrap; }
        .hbar-track {
            width: 100%;
            height: 11px;
            background: #F1F5F9;
            border-radius: 6px;
            overflow: hidden;
        }
        .hbar-fill { height: 100%; border-radius: 6px; }

        /* ---------------- RANKING TERRITORIAL ---------------- */
        .rank-row {
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.36rem 0;
            border-bottom: 1px solid #F1F5F9;
        }
        .rank-left { display: flex; align-items: center; gap: 0.48rem; min-width: 0; }
        .rank-bar { width: 3.5px; height: 24px; border-radius: 3px; flex-shrink: 0; }
        .rank-name { color: #0F172A; font-size: 0.80rem; font-weight: 700; line-height: 1.15; }
        .rank-pct { color: #64748B; font-size: 0.70rem; }
        .rank-val { color: #0F172A; font-size: 0.82rem; font-weight: 700; white-space: nowrap; }
        .rank-rest { margin-top: 0.45rem; color: #64748B; font-size: 0.72rem; line-height: 1.35; }
        .scale-legend {
            margin-top: 0.35rem;
            display: flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.69rem;
            color: #94A3B8;
        }
        .scale-gradient {
            flex: 1;
            height: 6px;
            border-radius: 3px;
            background: linear-gradient(90deg, #DBEAFE 0%, #60A5FA 45%, #2563EB 80%, #1E40AF 100%);
        }

        /* ---------------- TABLA EJECUTIVA CON BARRAS ---------------- */
        .exec-table { width: 100%; border-collapse: collapse; font-size: 0.81rem; }
        .exec-table th {
            text-align: left;
            font-size: 0.69rem;
            font-weight: 700;
            color: #64748B;
            letter-spacing: 0.05em;
            text-transform: uppercase;
            padding: 0.55rem 0.6rem;
            border-bottom: 1px solid #E2E8F0;
        }
        .exec-table th.num, .exec-table td.num { text-align: right; }
        .exec-table td {
            padding: 0.54rem 0.6rem;
            color: #1E293B;
            border-bottom: 1px solid #F1F5F9;
        }
        .exec-table tr:last-child td { border-bottom: none; }
        .bar-cell-wrap {
            position: relative;
            display: flex;
            align-items: center;
            justify-content: flex-end;
            height: 24px;
            border-radius: 4px;
            overflow: hidden;
        }
        .bar-cell-bg {
            position: absolute;
            right: 0;
            top: 0;
            bottom: 0;
            background: #DBEAFE;
            border-radius: 4px;
            z-index: 0;
        }
        .bar-cell-val {
            position: relative;
            z-index: 1;
            font-weight: 700;
            color: #0F172A;
            padding-right: 7px;
            font-size: 0.80rem;
        }

        /* ---------------- LECTURAS PARA LA DECISIÓN ---------------- */
        .insight-item { display: flex; gap: 0.65rem; margin-bottom: 0.78rem; align-items: flex-start; }
        .insight-num { color: #94A3B8; font-size: 0.76rem; font-weight: 700; padding-top: 0.1rem; min-width: 20px; }
        .insight-title { color: #0F172A; font-size: 0.83rem; font-weight: 700; line-height: 1.25; margin-bottom: 0.12rem; }
        .insight-body { color: #64748B; font-size: 0.75rem; line-height: 1.38; }
        .focus-box {
            margin-top: 0.65rem;
            background: #EFF6FF;
            border-left: 3.5px solid #2563EB;
            border-radius: 8px;
            padding: 0.8rem 0.95rem;
        }
        .focus-kicker {
            color: #2563EB;
            font-size: 0.69rem;
            font-weight: 800;
            letter-spacing: 0.06em;
            text-transform: uppercase;
            margin-bottom: 0.25rem;
        }
        .focus-main { color: #1E3A8A; font-size: 0.80rem; font-weight: 700; line-height: 1.35; margin-bottom: 0.25rem; }
        .focus-note { color: #64748B; font-size: 0.72rem; line-height: 1.35; }

        /* ---------------- NOTICIAS ---------------- */
        .news-card {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 0.75rem 0.95rem;
            margin-bottom: 0.6rem;
        }
        .news-title { font-size: 0.84rem; font-weight: 600; color: #0F172A; margin-bottom: 0.25rem; }
        .news-meta { font-size: 0.73rem; color: #64748B; }
        </style>
        """
    )


# ---------------------------------------------------------------------------
# Carga con caché desde SQLite
# ---------------------------------------------------------------------------
def ensure_database() -> None:
    if not DB_PATH.exists():
        with st.spinner("Construyendo repositorio híbrido SQLite (CSV oficial + Web Scraping ético)..."):
            build_database()


@st.cache_data(ttl=300)
def load_core_data() -> dict[str, Any]:
    df_sidpol = get_regional_sidpol()
    extra_codes = [10, 11, 12, 13, 14, 15, 16, 20, 21, 22, 30, 31, 40, 50, 51, 60, 80, 101, 102, 103, 107, 201, 202]
    df_extra = get_regional_indicators_by_codes(extra_codes)
    df_regions = get_regions_catalog()
    df_indicators = get_indicators_catalog()
    df_news = get_web_news()
    df_audit = get_scraping_audit_log()
    years = get_available_years_sidpol()
    return {
        "sidpol": df_sidpol,
        "extra": df_extra,
        "regions": df_regions,
        "indicators": df_indicators,
        "news": df_news,
        "audit": df_audit,
        "years": years,
    }


# ---------------------------------------------------------------------------
# Sidebar persistente
# ---------------------------------------------------------------------------
def render_sidebar() -> str:
    with st.sidebar:
        render_html(
            """
            <div class="sidebar-brand">
                <div class="sidebar-shield">🛡️</div>
                <div class="sidebar-title">Seguridad en el<br>Perú</div>
                <div class="sidebar-sub">Observatorio Académico</div>
            </div>
            """
        )

        nav_options = [
            "⊞  Resumen",
            "▤  Tipos de delito",
            "🗺  Regiones",
            "📈  Tendencias",
            "🗄  Fuentes de datos",
        ]
        selected = st.radio("Navegación", nav_options, index=0, label_visibility="collapsed")

        render_html(
            """
            <div class="sidebar-footer">
                <div class="sidebar-footer-title">🎓 Sistema Híbrido de Datos</div>
                <div class="sidebar-footer-text">
                    Datos oficiales MININTER / SIDPOL / INEI (155 663 registros) integrados con Web Scraping ético en SQLite y modelado ML.
                </div>
            </div>
            """
        )
    return selected.split("  ", 1)[1].strip()


# ---------------------------------------------------------------------------
# PÁGINA 1: RESUMEN
# ---------------------------------------------------------------------------
def render_resumen(data: dict[str, Any]) -> None:
    df_sidpol: pd.DataFrame = data["sidpol"]
    years: list[int] = data["years"]

    default_year = 2025 if 2025 in years else years[-1]
    year_labels = {y: (f"{y} (Corte Oct)" if y == 2026 else str(y)) for y in years}
    label_to_year = {v: k for k, v in year_labels.items()}

    regions_list = ["Todas las regiones"] + sorted(df_sidpol["region_nombre"].unique().tolist())
    crimes_list = ["Todos"] + [INDICADORES[c]["nombre_corto"] for c in SIDPOL_DELITO_CODES]

    header_placeholder = st.empty()
    render_html(
        """
        <div class="page-h1">Seguridad en el Perú: análisis y caracterización de la criminalidad</div>
        <div class="page-subtitle">Panorama analítico oficial para identificar delitos frecuentes, concentración territorial y prioridades de atención.</div>
        """
    )

    f1, f2, f3, f4 = st.columns([1.1, 1.45, 1.75, 1.95])
    with f1:
        yr_label = st.selectbox(
            "Año de corte",
            options=[year_labels[y] for y in reversed(years)],
            index=list(reversed(years)).index(default_year),
        )
        anio_sel = label_to_year[yr_label]
    with f2:
        start_yr_options = [y for y in years if y <= anio_sel]
        yr_inicio = st.selectbox("Desde (serie histórica)", options=start_yr_options, index=0)
    with f3:
        region_sel = st.selectbox("Región", options=regions_list, index=0)
    with f4:
        crime_sel = st.selectbox("Tipo de delito", options=crimes_list, index=0)

    pill_text = f"SERIE {yr_inicio}–{anio_sel} · MININTER" + (" (CORTE OCT 2026)" if anio_sel == 2026 else " (OFICIAL)")
    render_html(
        f"""
        <div class="top-meta-row">
            <div class="breadcrumb-txt">ANÁLISIS DE SEGURIDAD CIUDADANA / RESUMEN</div>
            <div class="status-pill">{esc(pill_text)}</div>
        </div>
        """,
        placeholder=header_placeholder,
    )

    # Filtrado dinámico
    df_filtered_all_years = df_sidpol.copy()
    if region_sel != "Todas las regiones":
        df_filtered_all_years = df_filtered_all_years[df_filtered_all_years["region_nombre"] == region_sel]
    if crime_sel != "Todos":
        df_filtered_all_years = df_filtered_all_years[df_filtered_all_years["indicador_nombre"] == crime_sel]

    df_curr = df_filtered_all_years[df_filtered_all_years["anio"] == anio_sel]
    prev_year = anio_sel - 1
    prev2_year = anio_sel - 2
    df_prev = df_filtered_all_years[df_filtered_all_years["anio"] == prev_year]
    df_prev2 = df_filtered_all_years[df_filtered_all_years["anio"] == prev2_year]

    total_curr = float(df_curr["valores"].sum())
    total_prev = float(df_prev["valores"].sum())
    total_prev2 = float(df_prev2["valores"].sum())
    has_prev = total_prev > 0
    diff_abs = (total_curr - total_prev) if has_prev else 0.0
    yoy_pct = ((total_curr - total_prev) / total_prev * 100.0) if has_prev else None
    prev_yoy_pct = ((total_prev - total_prev2) / total_prev2 * 100.0) if (has_prev and total_prev2 > 0) else None

    df_for_crime_rank = df_sidpol[df_sidpol["anio"] == anio_sel]
    if region_sel != "Todas las regiones":
        df_for_crime_rank = df_for_crime_rank[df_for_crime_rank["region_nombre"] == region_sel]
    crime_agg = (
        df_for_crime_rank.groupby(["indicador_code", "indicador_nombre", "indicador_color"], as_index=False)["valores"]
        .sum()
        .sort_values("valores", ascending=False)
        .reset_index(drop=True)
    )
    total_crime_scope = max(float(crime_agg["valores"].sum()), 1.0)
    top_crime_name = crime_agg.iloc[0]["indicador_nombre"] if not crime_agg.empty else "Sin datos"
    top_crime_val = float(crime_agg.iloc[0]["valores"]) if not crime_agg.empty else 0.0
    top_crime_pct = top_crime_val / total_crime_scope * 100.0
    if len(crime_agg) > 1:
        second_crime_name = crime_agg.iloc[1]["indicador_nombre"]
        diff_crime_12 = top_crime_val - float(crime_agg.iloc[1]["valores"])
        crime_sub2 = f"{fmt_int(diff_crime_12)} más que {second_crime_name.split(' (')[0]}"
    else:
        crime_sub2 = "Categoría única en selección"

    df_for_reg_rank = df_sidpol[df_sidpol["anio"] == anio_sel]
    if crime_sel != "Todos":
        df_for_reg_rank = df_for_reg_rank[df_for_reg_rank["indicador_nombre"] == crime_sel]
    reg_agg = (
        df_for_reg_rank.groupby(["region_code", "region_nombre", "geojson_name", "lat", "lon"], as_index=False)
        .agg(valores=("valores", "sum"), poblacion=("poblacion_proyectada", "max"))
        .sort_values("valores", ascending=False)
        .reset_index(drop=True)
    )
    total_reg_scope = max(float(reg_agg["valores"].sum()), 1.0)
    top_reg_name = reg_agg.iloc[0]["region_nombre"] if not reg_agg.empty else "Sin datos"
    top_reg_val = float(reg_agg.iloc[0]["valores"]) if not reg_agg.empty else 0.0
    top_reg_pct = top_reg_val / total_reg_scope * 100.0
    if len(reg_agg) > 1 and float(reg_agg.iloc[1]["valores"]) > 0:
        second_reg_name = reg_agg.iloc[1]["region_nombre"]
        ratio_12 = top_reg_val / float(reg_agg.iloc[1]["valores"])
        reg_sub2 = f"{ratio_12:.1f} veces {second_reg_name}".replace(".", ",")
    else:
        reg_sub2 = "Región líder del periodo"

    # ---------------- FILA 1: 4 TARJETAS KPI ----------------
    k1, k2, k3, k4 = st.columns(4)
    delta_cls = "kpi-delta-red" if (has_prev and diff_abs > 0) else ("kpi-delta-teal" if has_prev else "kpi-delta-blue")
    yoy_val_cls = "kpi-val-red" if (yoy_pct is not None and yoy_pct > 0) else ("kpi-val-teal" if yoy_pct is not None else "")
    yoy_display = fmt_pct(yoy_pct, 1, signed=True) if yoy_pct is not None else "N/D"
    if yoy_pct is None:
        yoy_sub1 = f"{anio_sel} · primer año de la serie"
        prev_yoy_txt = "Sin año previo comparable"
    elif anio_sel == 2026:
        yoy_sub1 = "Corte Oct 2026 vs. año completo 2025"
        prev_yoy_txt = "Comparación parcial (10 vs. 12 meses)"
    else:
        yoy_word = "aumento" if yoy_pct > 0 else "descenso"
        yoy_sub1 = f"{anio_sel} vs. {prev_year} · {yoy_word}"
        prev_yoy_txt = (
            f"Frente a {fmt_pct(prev_yoy_pct, 1, signed=True)} en {prev_year}"
            if prev_yoy_pct is not None
            else f"Base histórica inicial ({prev_year})"
        )
    kpi1_sub1 = f"{anio_sel} · {fmt_int(total_prev)} en {prev_year}" if has_prev else f"{anio_sel} · inicio de serie SIDPOL"
    kpi1_sub2 = (('+' if diff_abs > 0 else '') + fmt_int(diff_abs) + " registros") if has_prev else "Sin año previo en base"

    with k1:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Total de delitos registrados</div>
                <div class="kpi-value">{esc(fmt_int(total_curr))}</div>
                <div class="kpi-sub">{esc(kpi1_sub1)}</div>
                <div class="{delta_cls}">{esc(kpi1_sub2)}</div>
            </div>
            """
        )
    with k2:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Variación interanual</div>
                <div class="kpi-value {yoy_val_cls}">{esc(yoy_display)}</div>
                <div class="kpi-sub">{esc(yoy_sub1)}</div>
                <div class="{delta_cls}">{esc(prev_yoy_txt)}</div>
            </div>
            """
        )
    with k3:
        short_top_crime = "Patrimonio" if top_crime_name == "Delitos contra el patrimonio" else top_crime_name.replace(" (Ley 30364)", "")
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Categoría más frecuente</div>
                <div class="kpi-value kpi-value-sm" title="{esc(top_crime_name)}">{esc(short_top_crime)}</div>
                <div class="kpi-sub">{anio_sel} · {esc(fmt_int(top_crime_val))} registros ({esc(fmt_pct(top_crime_pct, 0))})</div>
                <div class="kpi-delta-blue">{esc(crime_sub2)}</div>
            </div>
            """
        )
    with k4:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Región con más registros</div>
                <div class="kpi-value kpi-value-sm" title="{esc(top_reg_name)}">{esc(top_reg_name)}</div>
                <div class="kpi-sub">{anio_sel} · {esc(fmt_int(top_reg_val))} registros ({esc(fmt_pct(top_reg_pct, 0))})</div>
                <div class="kpi-delta-blue">{esc(reg_sub2)}</div>
            </div>
            """
        )

    # ---------------- FILA 2: BANNER AUDIENCIA Y DECISIÓN ----------------
    render_html(
        """
        <div class="context-banner">
            <div class="context-kicker">Audiencia y decisión</div>
            <div class="context-line">Audiencia: analistas y coordinadores de seguridad ciudadana del Perú (MININTER, Gobiernos Regionales y COPROSEC).</div>
            <div class="context-question">Pregunta de negocio: ¿qué tipos de delitos y qué regiones requieren mayor atención prioritaria según los patrones oficiales e integrados?</div>
        </div>
        """
    )

    # ---------------- FILA 3: 3 PANELES UNIFICADOS ----------------
    c_left, c_mid, c_right = st.columns([1.15, 1.15, 1.35])

    # ---- Panel Izquierdo: Serie histórica ----
    with c_left:
        with st.container(border=True):
            ts_df = (
                df_filtered_all_years[
                    (df_filtered_all_years["anio"] >= yr_inicio) & (df_filtered_all_years["anio"] <= anio_sel)
                ]
                .groupby("anio", as_index=False)["valores"]
                .sum()
                .sort_values("anio")
            )
            first_yr = int(ts_df["anio"].min()) if not ts_df.empty else yr_inicio
            first_val = float(ts_df["valores"].iloc[0]) if not ts_df.empty else 1.0
            last_val = float(ts_df["valores"].iloc[-1]) if not ts_df.empty else 0.0
            cum_pct = ((last_val - first_val) / first_val * 100.0) if first_val > 0 else 0.0
            if yoy_pct is None:
                trend_title = f"Base histórica inicial ({anio_sel})"
            elif anio_sel == 2026:
                trend_title = f"Acumulado Oct 2026: {fmt_int(total_curr)}"
            else:
                trend_verb = "crecen" if yoy_pct >= 0 else "bajan"
                trend_title = f"Los registros {trend_verb} {fmt_pct(abs(yoy_pct), 1)}"
            scope_lbl = region_sel if region_sel != "Todas las regiones" else "Total nacional"

            render_html(
                f"""
                <div class="panel-header">
                    <div class="panel-title">{esc(trend_title)}</div>
                    <div class="panel-period">{first_yr}–{anio_sel}</div>
                </div>
                <div class="panel-sub">Delitos registrados · {esc(scope_lbl)}</div>
                """
            )

            fig_ts = go.Figure()
            fig_ts.add_trace(
                go.Scatter(
                    x=ts_df["anio"],
                    y=ts_df["valores"],
                    mode="lines+markers",
                    line=dict(color="#2563EB", width=2.6),
                    marker=dict(size=6, color="#2563EB", line=dict(color="#FFFFFF", width=1.2)),
                    fill="tozeroy",
                    fillcolor="rgba(37, 99, 235, 0.10)",
                    hovertemplate="<b>%{x}</b><br>Registros: %{y:,.0f}<extra></extra>",
                )
            )
            if not ts_df.empty:
                fig_ts.add_annotation(
                    x=int(ts_df["anio"].iloc[-1]),
                    y=last_val,
                    text=f"<b>{fmt_int(last_val)}</b>",
                    showarrow=False,
                    yshift=14,
                    font=dict(size=10.5, color="#2563EB"),
                )
            fig_ts.update_layout(
                height=230,
                margin=dict(l=8, r=14, t=18, b=8),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(tickmode="linear", dtick=1, showgrid=False, tickfont=dict(size=10, color="#94A3B8")),
                yaxis=dict(showgrid=True, gridcolor="#F1F5F9", zeroline=False, tickfont=dict(size=10, color="#94A3B8"), rangemode="tozero"),
                showlegend=False,
            )
            st.plotly_chart(fig_ts, width="stretch", config={"displayModeBar": False})
            render_html(
                f"""
                <div class="panel-foot-muted">
                    <span><span style="color:#2563EB;">■</span> {esc(scope_lbl)}</span>
                    <span style="font-weight:600; color:#475569;">{esc(fmt_pct(cum_pct, 1, signed=True))} desde {first_yr}</span>
                </div>
                """
            )

    # ---- Panel Central: Barras horizontales Top 5 delitos ----
    with c_mid:
        with st.container(border=True):
            top5 = crime_agg.head(5).copy()
            max_bar = max(float(top5["valores"].max()), 1.0) if not top5.empty else 1.0
            top2_sum = float(top5.head(2)["valores"].sum()) if len(top5) >= 2 else float(top5["valores"].sum())
            top2_pct = top2_sum / total_crime_scope * 100.0
            palette = ["#2563EB", "#0D9488", "#60A5FA", "#93C5FD", "#CBD5E1"]

            bars_parts = []
            for idx, row in top5.iterrows():
                cname = row["indicador_nombre"].replace(" (Ley 30364)", "")
                cval = float(row["valores"])
                cpct = cval / total_crime_scope * 100.0
                width_pct = max(4.0, (cval / max_bar) * 100.0)
                bar_color = palette[min(idx, len(palette) - 1)]
                bars_parts.append(
                    f'<div class="hbar-item">'
                    f'<div class="hbar-meta">'
                    f'<div class="hbar-name" title="{esc(row["indicador_nombre"])}">{esc(cname)}</div>'
                    f'<div class="hbar-num">{esc(fmt_int(cval))} · {esc(fmt_pct(cpct, 1))}</div>'
                    f'</div>'
                    f'<div class="hbar-track"><div class="hbar-fill" style="width:{width_pct:.1f}%; background:{bar_color};"></div></div>'
                    f'</div>'
                )
            bars_html = "\n".join(bars_parts)

            top2_label = (
                "Patrimonio y violencia psicológica"
                if len(top5) >= 2 and top5.iloc[0]["indicador_code"] == 2 and top5.iloc[1]["indicador_code"] == 4
                else "Los 2 delitos principales"
            )
            render_html(
                f"""
                <div class="panel-header">
                    <div class="panel-title">{esc(top2_label)} reúnen el {esc(fmt_pct(top2_pct, 0))}</div>
                    <div class="panel-period">{anio_sel}</div>
                </div>
                <div class="panel-sub">Registros y participación en el total (Top 5 SIDPOL)</div>
                {bars_html}
                <div class="panel-foot-blue">{esc(top2_label)} concentran el {esc(fmt_pct(top2_pct, 1))} del total registrado.</div>
                """
            )

    # ---- Panel Derecho: Mapa del Perú + Top 4 Regiones ----
    with c_right:
        with st.container(border=True):
            top4_reg = reg_agg.head(4).copy()
            resto_val = float(reg_agg.iloc[4:]["valores"].sum()) if len(reg_agg) > 4 else 0.0
            resto_pct = resto_val / total_reg_scope * 100.0
            bar_shades = ["#1E40AF", "#2563EB", "#60A5FA", "#93C5FD"]

            render_html(
                f"""
                <div class="panel-header">
                    <div class="panel-title">{esc(top_reg_name)} concentra {esc(fmt_pct(top_reg_pct, 0))} del total</div>
                    <div class="panel-period">{anio_sel}</div>
                </div>
                <div class="panel-sub">Esquema territorial del Perú · registros {anio_sel}</div>
                """
            )

            m_col, r_col = st.columns([1.05, 1.15])
            with m_col:
                fig_map = build_peru_summary_map(reg_agg, value_col="valores", title_metric="Denuncias", height=230)
                st.plotly_chart(fig_map, width="stretch", config={"displayModeBar": False})
            with r_col:
                rank_parts = []
                for i, row in top4_reg.iterrows():
                    rname = row["region_nombre"]
                    rval = float(row["valores"])
                    rpct = rval / total_reg_scope * 100.0
                    shade = bar_shades[min(i, len(bar_shades) - 1)]
                    rank_parts.append(
                        f'<div class="rank-row">'
                        f'<div class="rank-left">'
                        f'<div class="rank-bar" style="background:{shade};"></div>'
                        f'<div><div class="rank-name">{i + 1}. {esc(rname)}</div>'
                        f'<div class="rank-pct">{esc(fmt_pct(rpct, 1))} del total</div></div>'
                        f'</div>'
                        f'<div class="rank-val">{esc(fmt_int(rval))}</div>'
                        f'</div>'
                    )
                rank_parts.append(
                    f'<div class="rank-rest"><b>Resto del país ({max(len(reg_agg) - 4, 0)} regiones):</b> '
                    f'{esc(fmt_int(resto_val))} ({esc(fmt_pct(resto_pct, 1))})</div>'
                )
                render_html("\n".join(rank_parts))

            min_r = float(reg_agg["valores"].min()) if not reg_agg.empty else 0.0
            max_r = float(reg_agg["valores"].max()) if not reg_agg.empty else 0.0
            render_html(
                f"""
                <div class="scale-legend">
                    <span>Registros</span>
                    <span>{esc(fmt_int(min_r))}</span>
                    <div class="scale-gradient"></div>
                    <span>{esc(fmt_int(max_r))}</span>
                </div>
                """
            )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # ---------------- FILA 4: DETALLE DE COMBINACIONES + LECTURAS PARA LA DECISIÓN ----------------
    b_left, b_right = st.columns([1.75, 1.15])

    with b_left:
        with st.container(border=True):
            combo_df = (
                df_curr.groupby(["region_nombre", "indicador_nombre", "anio"], as_index=False)
                .agg(valores=("valores", "sum"), tasa_100k=("tasa_100k", "mean"))
                .sort_values("valores", ascending=False)
            )
            n_total_combos = len(combo_df)
            top_combos = combo_df.head(8)
            max_combo_val = max(float(top_combos["valores"].max()), 1.0) if not top_combos.empty else 1.0

            row_parts = []
            if top_combos.empty:
                row_parts.append(
                    '<tr><td colspan="5" style="text-align:center; color:#94A3B8; padding:1.2rem;">'
                    'Sin registros SIDPOL para la combinación seleccionada.</td></tr>'
                )
            else:
                for _, r in top_combos.iterrows():
                    v = float(r["valores"])
                    tasa = float(r["tasa_100k"]) if pd.notna(r["tasa_100k"]) else 0.0
                    bar_w = max(8.0, (v / max_combo_val) * 100.0)
                    row_parts.append(
                        f'<tr>'
                        f'<td style="font-weight:600;">{esc(r["region_nombre"])}</td>'
                        f'<td>{esc(r["indicador_nombre"].replace(" (Ley 30364)", ""))}</td>'
                        f'<td>{int(r["anio"])}</td>'
                        f'<td class="num" style="color:#64748B;">{tasa:,.1f}</td>'
                        f'<td class="num" style="width:170px;">'
                        f'<div class="bar-cell-wrap">'
                        f'<div class="bar-cell-bg" style="width:{bar_w:.1f}%;"></div>'
                        f'<span class="bar-cell-val">{esc(fmt_int(v))}</span>'
                        f'</div></td></tr>'
                    )
            rows_html = "\n".join(row_parts)

            render_html(
                f"""
                <div class="panel-header">
                    <div class="panel-title">Detalle de combinaciones seleccionadas</div>
                    <div class="panel-period">Top {len(top_combos)} de {n_total_combos} combinaciones</div>
                </div>
                <table class="exec-table">
                    <thead>
                        <tr>
                            <th>Región</th>
                            <th>Tipo de delito</th>
                            <th>Periodo</th>
                            <th class="num">Tasa / 100k</th>
                            <th class="num">Cantidad de registros</th>
                        </tr>
                    </thead>
                    <tbody>{rows_html}</tbody>
                </table>
                <div class="panel-foot-muted" style="margin-top:0.55rem;">
                    <span>Sombreado proporcional a la cantidad de denuncias de cada combinación · Fuente: SIDPOL (MININTER).</span>
                </div>
                """
            )
            if not combo_df.empty:
                export_csv = combo_df.to_csv(index=False).encode("utf-8-sig")
                st.download_button(
                    f"⬇️ Exportar combinaciones filtradas ({anio_sel}) en CSV",
                    data=export_csv,
                    file_name=f"seguridad_peru_resumen_{anio_sel}.csv",
                    mime="text/csv",
                )

    with b_right:
        with st.container(border=True):
            df_ext_yr = df_sidpol[(df_sidpol["anio"] == anio_sel) & (df_sidpol["indicador_code"] == 7)].sort_values(
                "tasa_100k", ascending=False
            )
            if not df_ext_yr.empty:
                ext_top_reg = df_ext_yr.iloc[0]["region_nombre"]
                ext_top_rate = float(df_ext_yr.iloc[0]["tasa_100k"])
                ext_top_cnt = float(df_ext_yr.iloc[0]["valores"])
                ext_nat_rate = float(df_ext_yr["valores"].sum() / df_ext_yr["poblacion_proyectada"].sum() * 100_000.0)
                ins3_title = f"Extorsión presiona a {ext_top_reg}"
                ins3_body = (
                    f"Tasa de {ext_top_rate:.1f} por 100k hab. vs. {ext_nat_rate:.1f} nacional "
                    f"({fmt_int(ext_top_cnt)} denuncias registradas en {anio_sel})."
                ).replace(".", ",")
            else:
                ext_top_reg = "el corredor norte"
                ins3_title = "Presión diferenciada por tipo de delito"
                ins3_body = "Se recomienda monitorear tasas normalizadas por población además del volumen absoluto."

            ins1_title = f"Prioridad por volumen: {top2_label.lower()}"
            ins1_body = f"{fmt_int(top2_sum)} registros en {anio_sel}; reúnen el {fmt_pct(top2_pct, 1)} del total en el ámbito analizado."

            ins2_title = f"{top_reg_name} concentra {fmt_pct(top_reg_pct, 0)} de registros"
            top_reg_top_crime_df = df_sidpol[
                (df_sidpol["anio"] == anio_sel) & (df_sidpol["region_nombre"] == top_reg_name)
            ].sort_values("valores", ascending=False)
            if not top_reg_top_crime_df.empty:
                tr_c_name = top_reg_top_crime_df.iloc[0]["indicador_nombre"].replace(" (Ley 30364)", "").lower()
                tr_c_val = float(top_reg_top_crime_df.iloc[0]["valores"])
                ins2_body = f"{fmt_int(top_reg_val)} registros en total; {fmt_int(tr_c_val)} corresponden a {tr_c_name}."
            else:
                ins2_body = f"{fmt_int(top_reg_val)} denuncias registradas en {anio_sel}."

            render_html(
                f"""
                <div class="panel-header">
                    <div class="panel-title">Lecturas para la decisión</div>
                    <div class="panel-period">DINÁMICO · {anio_sel}</div>
                </div>
                <div style="margin-top:0.55rem;">
                    <div class="insight-item">
                        <div class="insight-num">01</div>
                        <div>
                            <div class="insight-title">{esc(ins1_title)}</div>
                            <div class="insight-body">{esc(ins1_body)}</div>
                        </div>
                    </div>
                    <div class="insight-item">
                        <div class="insight-num">02</div>
                        <div>
                            <div class="insight-title">{esc(ins2_title)}</div>
                            <div class="insight-body">{esc(ins2_body)}</div>
                        </div>
                    </div>
                    <div class="insight-item">
                        <div class="insight-num">03</div>
                        <div>
                            <div class="insight-title">{esc(ins3_title)}</div>
                            <div class="insight-body">{esc(ins3_body)}</div>
                        </div>
                    </div>
                </div>
                <div class="focus-box">
                    <div class="focus-kicker">↗ FOCO PROPUESTO</div>
                    <div class="focus-main">
                        Priorizar prevención de delitos patrimoniales y violencia familiar en {esc(top_reg_name)}, y despliegue especializado contra la extorsión en {esc(ext_top_reg)}.
                    </div>
                    <div class="focus-note">
                        Complementar volumen absoluto con tasas por cada 100 000 habitantes e índice de riesgo en la pestaña Regiones antes de asignar recursos.
                    </div>
                </div>
                """
            )


# ---------------------------------------------------------------------------
# PÁGINA 2: TIPOS DE DELITO
# ---------------------------------------------------------------------------
def render_tipos_delito(data: dict[str, Any]) -> None:
    df_sidpol: pd.DataFrame = data["sidpol"]
    df_extra: pd.DataFrame = data["extra"]
    years: list[int] = data["years"]

    render_html(
        """
        <div class="top-meta-row">
            <div class="breadcrumb-txt">ANÁLISIS DE SEGURIDAD CIUDADANA / TIPOS DE DELITO</div>
            <div class="status-pill">DICCIONARIO DECODIFICADO · SIDPOL / ENAPRES / ENDES</div>
        </div>
        <div class="page-h1">Desglose por tipología delictiva y victimización</div>
        <div class="page-subtitle">Comparación entre volumen de denuncias policiales (SIDPOL), tasas normalizadas por población y encuestas de victimización (INEI).</div>
        """
    )

    c1, c2 = st.columns([1.2, 2.5])
    with c1:
        anio_sel = st.selectbox("Año de análisis", options=list(reversed(years)), index=1 if 2025 in years else 0, key="td_year")
    with c2:
        metric_mode = st.radio(
            "Métrica de comparación",
            ["Volumen total de denuncias", "Tasa nacional por 100 000 habitantes"],
            horizontal=True,
        )

    sub = df_sidpol[df_sidpol["anio"] == anio_sel]
    agg = sub.groupby(["indicador_code", "indicador_nombre", "indicador_color"], as_index=False).agg(valores=("valores", "sum"))
    nat_pop = float(sub.groupby("region_code")["poblacion_proyectada"].max().sum())
    agg["tasa_100k"] = (agg["valores"] / max(nat_pop, 1.0)) * 100_000.0
    agg = agg.sort_values("valores", ascending=True)

    col_plot = "valores" if metric_mode == "Volumen total de denuncias" else "tasa_100k"
    x_label = "Denuncias registradas" if col_plot == "valores" else "Tasa por cada 100 000 habitantes"

    left, right = st.columns([1.35, 1.15])
    with left:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Comparativa de los 9 delitos SIDPOL (PNP)</div>'
                '<div class="panel-sub">Códigos policiales 1 al 9 decodificados mediante el diccionario oficial MININTER</div>'
            )
            fig = px.bar(
                agg,
                x=col_plot,
                y="indicador_nombre",
                orientation="h",
                color="indicador_nombre",
                color_discrete_map=dict(zip(agg["indicador_nombre"], agg["indicador_color"])),
                text=agg[col_plot].map(lambda v: fmt_int(v) if col_plot == "valores" else f"{v:.1f}"),
            )
            fig.update_traces(textposition="outside", cliponaxis=False, showlegend=False)
            fig.update_layout(
                height=380,
                margin=dict(l=8, r=82, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(title=x_label, gridcolor="#F1F5F9"),
                yaxis=dict(title=""),
            )
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})

    with right:
        with st.container(border=True):
            top10_regs = sub.groupby("region_nombre")["valores"].sum().sort_values(ascending=False).head(10).index.tolist()
            hm_df = (
                sub[sub["region_nombre"].isin(top10_regs)]
                .pivot_table(index="region_nombre", columns="indicador_nombre", values="tasa_100k", aggfunc="mean")
                .fillna(0)
            )
            hm_df.columns = [
                c.replace(" (Ley 30364)", "")
                .replace("Delitos contra el patrimonio", "Patrimonio")
                .replace("Microcomercialización de drogas", "Microcom. drogas")
                for c in hm_df.columns
            ]
            render_html(
                '<div class="panel-title">Intensidad delictiva por región (Tasa / 100k hab.)</div>'
                '<div class="panel-sub">Top 10 regiones · permite detectar delitos desproporcionados en cada territorio</div>'
            )
            fig_hm = px.imshow(hm_df, color_continuous_scale="Blues", aspect="auto", labels=dict(color="Tasa / 100k"))
            fig_hm.update_layout(
                height=380,
                margin=dict(l=8, r=8, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(tickangle=-35, tickfont=dict(size=9.5)),
                yaxis=dict(title="", tickfont=dict(size=10)),
            )
            st.plotly_chart(fig_hm, width="stretch", config={"displayModeBar": False})

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)
    with st.container(border=True):
        render_html(
            '<div class="panel-title">Indicadores complementarios del Observatorio (Encuestas INEI y Factores de Riesgo)</div>'
            '<div class="panel-sub">Explora los códigos 10–80 del diccionario: victimización (ENAPRES), violencia contra la mujer (ENDES), homicidios (CEIC) y violencia escolar (SISEVE).</div>'
        )
        fam_map = {
            "Victimización (ENAPRES · %)": [10, 11, 12, 13, 14, 15, 16],
            "Violencia contra la Mujer (ENDES · %)": [20, 21, 22],
            "Homicidios y Feminicidios (CEIC)": [30, 31],
            "Factores de Riesgo Social (SISEVE / NINI / Drogas)": [40, 50, 51, 60, 80],
        }
        fam_sel = st.selectbox("Familia de indicadores del diccionario", list(fam_map.keys()))
        df_fam = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"].isin(fam_map[fam_sel]))]
        if not df_fam.empty:
            latest_yr = int(df_fam["anio"].max())
            ind_pick = st.selectbox(f"Indicador específico (último año disponible: {latest_yr})", df_fam["indicador_nombre"].unique().tolist())
            df_ind = df_fam[(df_fam["indicador_nombre"] == ind_pick) & (df_fam["anio"] == latest_yr)].sort_values("valores", ascending=False)
            fig_e = px.bar(
                df_ind,
                x="region_nombre",
                y="valores",
                color="valores",
                color_continuous_scale="Teal",
                labels={"region_nombre": "Región", "valores": df_ind["indicador_unidad"].iloc[0]},
            )
            fig_e.update_layout(
                height=320,
                margin=dict(l=8, r=8, t=12, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                coloraxis_showscale=False,
                xaxis=dict(tickangle=-40),
            )
            st.plotly_chart(fig_e, width="stretch", config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# PÁGINA 3: REGIONES (Integración Open Data + Web Scraping + K-Means + Capacidad)
# ---------------------------------------------------------------------------
def render_regiones(data: dict[str, Any]) -> None:
    df_sidpol: pd.DataFrame = data["sidpol"]
    df_extra: pd.DataFrame = data["extra"]
    df_news: pd.DataFrame = data["news"]
    years: list[int] = data["years"]

    render_html(
        """
        <div class="top-meta-row">
            <div class="breadcrumb-txt">ANÁLISIS DE SEGURIDAD CIUDADANA / REGIONES Y MODELO DE RIESGO</div>
            <div class="status-pill">INTEGRACIÓN SQL + CLUSTERING K-MEANS</div>
        </div>
        <div class="page-h1">Concentración territorial e Índice Compuesto de Riesgo</div>
        <div class="page-subtitle">Cruce por llave común (Departamento) entre denuncias oficiales (SIDPOL/CEIC/ENAPRES) y variables territoriales/económicas extraídas por Web Scraping.</div>
        """
    )

    f1, f2, f3 = st.columns([1.0, 1.8, 1.8])
    with f1:
        full_years = [y for y in years if y <= 2025]
        anio_sel = st.selectbox("Año evaluado", options=list(reversed(full_years)), index=0, key="reg_year")
    with f2:
        map_metric = st.selectbox(
            "Variable en el mapa del Perú",
            [
                "Índice Compuesto de Riesgo (0-100)",
                "Tasa total de delitos / 100k hab.",
                "Tasa de extorsión / 100k hab.",
                "Volumen total de denuncias",
            ],
        )
    with f3:
        reg_opts = sorted(df_sidpol["region_nombre"].unique().tolist())
        reg_focus = st.selectbox(
            "Inspeccionar región (subregional + noticias web)",
            options=reg_opts,
            index=reg_opts.index("Lima Metropolitana") if "Lima Metropolitana" in reg_opts else 0,
        )

    with st.expander("🎛️ Simulador de Priorización: ajustar pesos del Índice Compuesto de Riesgo (Toma de Decisiones)"):
        sw1, sw2, sw3, sw4, sw5 = st.columns(5)
        with sw1:
            w_pat = st.slider("Patrimonio (%)", 0, 50, 25, step=5)
        with sw2:
            w_ext = st.slider("Extorsión (%)", 0, 50, 22, step=1)
        with sw3:
            w_hom = st.slider("Homicidios (%)", 0, 50, 20, step=5)
        with sw4:
            w_vio = st.slider("Violencia Fam. (%)", 0, 50, 15, step=5)
        with sw5:
            w_vic = st.slider("Victimización (%)", 0, 50, 10, step=5)
        st.caption("Los pesos se normalizan automáticamente al 100 % junto con delitos informáticos (5 %) y densidad territorial (3 %).")

    custom_w = {
        "tasa_patrimonio": w_pat,
        "tasa_extorsion": w_ext,
        "tasa_homicidios": w_hom,
        "tasa_violencia_fam": w_vio,
        "pct_victimizacion": w_vic,
        "tasa_informatico": 5,
        "log_densidad": 3,
    }
    risk_df, model_meta = compute_regional_risk_model(df_sidpol, df_extra, target_year=anio_sel, custom_weights=custom_w)

    # KPIs del modelo
    m1, m2, m3, m4 = st.columns(4)
    crit_cnt = int((risk_df["nivel_riesgo"] == "Crítico").sum())
    alto_cnt = int((risk_df["nivel_riesgo"] == "Alto").sum())
    top_risk = risk_df.iloc[0]
    corr_val = risk_df["tasa_total_100k"].corr(risk_df["log_densidad"])

    with m1:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Región de mayor riesgo compuesto</div>
                <div class="kpi-value kpi-value-sm kpi-val-red">{esc(top_risk['region_nombre'])}</div>
                <div class="kpi-sub">Índice: {top_risk['indice_riesgo']:.1f} / 100 · Nivel {esc(top_risk['nivel_riesgo'])}</div>
            </div>
            """
        )
    with m2:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Regiones en Riesgo Crítico / Alto</div>
                <div class="kpi-value">{crit_cnt + alto_cnt} <span style="font-size:1rem; color:#64748B;">/ {len(risk_df)}</span></div>
                <div class="kpi-sub">{crit_cnt} Crítico · {alto_cnt} Alto (K-Means k={model_meta['n_clusters']})</div>
            </div>
            """
        )
    with m3:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Calidad de segmentación (Silhouette)</div>
                <div class="kpi-value">{model_meta['silhouette_score']:.3f}</div>
                <div class="kpi-sub">6 dimensiones delictivas estandarizadas (K-Means)</div>
            </div>
            """
        )
    with m4:
        render_html(
            f"""
            <div class="kpi-card">
                <div class="kpi-label">Correlación Delito vs. Densidad (Web)</div>
                <div class="kpi-value">{corr_val:+.2f}</div>
                <div class="kpi-sub">Relación Pearson tasa/100k vs. log(densidad km²)</div>
            </div>
            """
        )

    st.markdown("<div style='height:0.7rem;'></div>", unsafe_allow_html=True)

    col_map, col_sc = st.columns([1.05, 1.35])
    metric_cfg = {
        "Índice Compuesto de Riesgo (0-100)": ("indice_riesgo", "Índice Riesgo", "YlOrRd"),
        "Tasa total de delitos / 100k hab.": ("tasa_total_100k", "Tasa / 100k", "Blues"),
        "Tasa de extorsión / 100k hab.": ("tasa_extorsion", "Extorsión / 100k", "Reds"),
        "Volumen total de denuncias": ("total_denuncias", "Denuncias", "Blues"),
    }
    vcol, vlbl, cscale = metric_cfg[map_metric]
    coords = df_sidpol[["region_code", "lat", "lon"]].drop_duplicates("region_code")
    risk_map_df = risk_df.merge(coords, on="region_code", how="left")

    with col_map:
        with st.container(border=True):
            render_html(
                f'<div class="panel-title">Mapa coroplético: {esc(map_metric)}</div>'
                f'<div class="panel-sub">Año {anio_sel} · Pasa el cursor sobre cada departamento para ver detalle</div>'
            )
            fig_det_map = build_peru_detailed_map(risk_map_df, value_col=vcol, metric_label=vlbl, color_scale=cscale, height=455)
            st.plotly_chart(fig_det_map, width="stretch", config={"displayModeBar": False})

    with col_sc:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Clústeres K-Means: Riesgo vs. Contexto Socioeconómico (Web Scraping)</div>'
                '<div class="panel-sub">Integración directa: cruza el Índice de Riesgo (MININTER) con variables económicas y territoriales extraídas de la web</div>'
            )
            x_axis_choice = st.radio(
                "Variable web (Eje X)",
                ["Ingreso Familiar per cápita (S/ · Web)", "Densidad poblacional (hab./km² · Web)"],
                horizontal=True,
                label_visibility="collapsed",
            )
            is_ing = "Ingreso" in x_axis_choice
            x_col = "ingreso_familiar_soles" if is_ing else "densidad_poblacional_km2"
            x_title = (
                "Ingreso Familiar per cápita mensual (S/ · Web Scraping)"
                if is_ing
                else "Densidad poblacional (hab./km², escala log · Web Scraping)"
            )
            fig_sc = px.scatter(
                risk_df,
                x=x_col,
                y="indice_riesgo",
                size="total_denuncias",
                color="nivel_riesgo",
                color_discrete_map={"Crítico": "#DC2626", "Alto": "#EA580C", "Moderado": "#2563EB", "Bajo": "#0D9488"},
                hover_name="region_nombre",
                log_x=not is_ing,
                size_max=44,
                hover_data={
                    "macrorregion": True,
                    "cluster_kmeans": True,
                    "tasa_total_100k": ":.1f",
                    "tasa_extorsion": ":.1f",
                    "tasa_homicidios": ":.1f",
                    "ingreso_familiar_soles": ":.1f",
                    "idh_web": ":.3f",
                    "total_denuncias": ":,.0f",
                },
                labels={x_col: x_title, "indice_riesgo": "Índice Compuesto de Riesgo (0–100)", "nivel_riesgo": "Nivel Riesgo"},
            )
            fig_sc.update_layout(
                height=340,
                margin=dict(l=10, r=10, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9", range=[0, 105]),
                legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
            )
            st.plotly_chart(fig_sc, width="stretch", config={"displayModeBar": False})
            corr_ing = risk_df["indice_riesgo"].corr(risk_df["ingreso_familiar_soles"])
            render_html(
                f"""
                <div class="focus-box" style="margin-top:0.2rem;">
                    <div class="focus-kicker">IMPACTO EN LA ECONOMÍA PERUANA (COMERCIO · MYPES · TURISMO)</div>
                    <div class="focus-main">Correlación positiva entre Ingreso Familiar per cápita e Índice de Riesgo (r = {corr_ing:+.2f})</div>
                    <div class="focus-note">Las economías regionales con mayor dinamismo comercial y urbano (Lima, Callao, La Libertad, Arequipa, Ica, Madre de Dios) concentran la presión de extorsión y delitos patrimoniales, encareciendo los costos operativos de MYPES, transporte y turismo.</div>
                </div>
                """
            )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Ranking completo
    with st.container(border=True):
        render_html(
            '<div class="panel-title">Ranking completo de las 26 regiones del Perú (Modelo de Riesgo Integrado)</div>'
            '<div class="panel-sub">Combina tasas SIDPOL, homicidios CEIC, victimización ENAPRES y superficie/ingreso obtenidos vía Web Scraping</div>'
        )
        show_cols = risk_df[
            [
                "ranking_riesgo",
                "region_nombre",
                "macrorregion",
                "nivel_riesgo",
                "cluster_kmeans",
                "indice_riesgo",
                "total_denuncias",
                "tasa_total_100k",
                "tasa_extorsion",
                "tasa_homicidios",
                "pct_victimizacion",
                "densidad_poblacional_km2",
                "ingreso_familiar_soles",
            ]
        ].rename(
            columns={
                "ranking_riesgo": "#",
                "region_nombre": "Región",
                "macrorregion": "Macrorregión",
                "nivel_riesgo": "Nivel Riesgo",
                "cluster_kmeans": "Clúster K-Means",
                "indice_riesgo": "Índice Riesgo",
                "total_denuncias": "Denuncias",
                "tasa_total_100k": "Tasa / 100k",
                "tasa_extorsion": "Extorsión / 100k",
                "tasa_homicidios": "Homicidios / 100k",
                "pct_victimizacion": "Victimización %",
                "densidad_poblacional_km2": "Densidad (hab/km²)",
                "ingreso_familiar_soles": "Ingreso Fam. (S/ · Web)",
            }
        )
        st.dataframe(show_cols, width="stretch", hide_index=True)

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Brecha de Capacidad Operativa (SIUP PNP + RENAMU Serenazgo)
    ser_df = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 102)][["region_code", "valores"]].rename(
        columns={"valores": "efectivos_serenazgo"}
    )
    cam_df = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 107)][["region_code", "valores"]].rename(
        columns={"valores": "camaras_vigilancia"}
    )
    pnp_df = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 202)][["region_code", "valores"]].rename(
        columns={"valores": "efectivos_pnp"}
    )
    cap_df = (
        risk_df[["region_code", "region_nombre", "total_denuncias", "nivel_riesgo"]]
        .merge(ser_df, on="region_code", how="left")
        .merge(pnp_df, on="region_code", how="left")
        .merge(cam_df, on="region_code", how="left")
        .fillna(0.0)
    )
    cap_df["fuerza_total"] = cap_df["efectivos_serenazgo"] + cap_df["efectivos_pnp"]
    cap_df["denuncias_por_efectivo"] = cap_df["total_denuncias"] / cap_df["fuerza_total"].replace(0, np.nan)
    cap_top = cap_df.dropna(subset=["denuncias_por_efectivo"]).sort_values("denuncias_por_efectivo", ascending=False).head(12)

    if not cap_top.empty:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Brecha de Capacidad Operativa: Denuncias por cada efectivo (PNP + Serenazgo)</div>'
                '<div class="panel-sub">Cruce de demanda delictiva (SIDPOL) frente a recursos humanos reales (SIUP PNP 2024 + RENAMU Serenazgo 2025) para priorizar refuerzos</div>'
            )
            fig_cap = px.bar(
                cap_top.sort_values("denuncias_por_efectivo", ascending=True),
                x="denuncias_por_efectivo",
                y="region_nombre",
                orientation="h",
                color="nivel_riesgo",
                color_discrete_map={"Crítico": "#DC2626", "Alto": "#EA580C", "Moderado": "#2563EB", "Bajo": "#0D9488"},
                hover_data={
                    "total_denuncias": ":,.0f",
                    "efectivos_pnp": ":,.0f",
                    "efectivos_serenazgo": ":,.0f",
                    "camaras_vigilancia": ":,.0f",
                },
                labels={
                    "denuncias_por_efectivo": f"Denuncias ({anio_sel}) por cada efectivo (PNP + Serenazgo)",
                    "region_nombre": "",
                    "nivel_riesgo": "Nivel Riesgo",
                },
            )
            fig_cap.update_layout(
                height=340,
                margin=dict(l=8, r=20, t=10, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(gridcolor="#F1F5F9"),
                legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="right", x=1),
            )
            st.plotly_chart(fig_cap, width="stretch", config={"displayModeBar": False})

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Desglose subregional + Noticias scrapeadas
    reg_row = risk_df[risk_df["region_nombre"] == reg_focus].iloc[0]
    rc_code = int(reg_row["region_code"])
    rc_dept_key = str(reg_row["dept_key"])

    sub_l, sub_r = st.columns([1.15, 1.15])
    with sub_l:
        with st.container(border=True):
            render_html(
                f'<div class="panel-title">Desglose provincial y distrital: {esc(reg_focus)} ({anio_sel})</div>'
                '<div class="panel-sub">Principales UBIGEOs locales (Ámbitos 2 y 3 del CSV oficial)</div>'
            )
            sub_df = get_subregional_summary(rc_code, anio_sel)
            if not sub_df.empty:
                st.dataframe(
                    sub_df.head(15).rename(
                        columns={
                            "ambito_nombre": "Ámbito",
                            "ubigeo_dash": "UBIGEO",
                            "indicador_nombre": "Delito",
                            "valores": "Denuncias",
                            "tasa_100k": "Tasa / 100k",
                        }
                    )[["Ámbito", "UBIGEO", "Delito", "Denuncias", "Tasa / 100k"]],
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No hay desglose subregional disponible para esta selección.")

    with sub_r:
        with st.container(border=True):
            render_html(
                f'<div class="panel-title">Alertas y noticias recientes vinculadas ({esc(reg_focus)})</div>'
                '<div class="panel-sub">Datos no estructurados extraídos vía Web Scraping (unión por llave territorial)</div>'
            )
            reg_news = df_news[(df_news["dept_key"] == rc_dept_key) | (df_news["dept_key"] == "nacional")].head(6)
            if not reg_news.empty:
                news_parts = []
                for _, nr in reg_news.iterrows():
                    link = safe_url(nr["url"])
                    news_parts.append(
                        f'<div class="news-card">'
                        f'<div class="news-title"><a href="{link}" target="_blank" rel="noopener noreferrer" '
                        f'style="color:#0F172A; text-decoration:none;">{esc(nr["titular"])} ↗</a></div>'
                        f'<div class="news-meta"><b>{esc(nr["region_detectada"])}</b> · {esc(nr["delito_detectado"])} · '
                        f'{esc(nr["fuente"])} · {esc(nr["fecha_publicacion"])}</div>'
                        f'</div>'
                    )
                render_html("\n".join(news_parts))
            else:
                st.info("No se encontraron noticias recientes. Puedes actualizar el scraping en 'Fuentes de datos'.")


# ---------------------------------------------------------------------------
# PÁGINA 4: TENDENCIAS Y MODELO PREDICTIVO
# ---------------------------------------------------------------------------
def render_tendencias(data: dict[str, Any]) -> None:
    df_sidpol: pd.DataFrame = data["sidpol"]
    df_extra: pd.DataFrame = data["extra"]

    render_html(
        """
        <div class="top-meta-row">
            <div class="breadcrumb-txt">ANÁLISIS DE SEGURIDAD CIUDADANA / TENDENCIAS Y PRONÓSTICO</div>
            <div class="status-pill">MODELO PREDICTIVO RIDGE · 2018–2027</div>
        </div>
        <div class="page-h1">Evolución histórica, amenazas emergentes y proyecciones</div>
        <div class="page-subtitle">Identificación de delitos en expansión exponencial, proyección estadística de cierre 2026–2027 y brecha de subregistro (ENAPRES vs. SIDPOL).</div>
        """
    )

    tf1, tf2 = st.columns([1.4, 1.6])
    with tf1:
        yr_range = st.slider(
            "Ventana histórica de análisis y entrenamiento (años completos)",
            min_value=2018,
            max_value=2025,
            value=(2018, 2025),
            step=1,
        )
    with tf2:
        reg_t_opts = ["Todas las regiones (Nacional)"] + sorted(df_sidpol["region_nombre"].unique().tolist())
        reg_t_sel = st.selectbox("Ámbito territorial de tendencia y pronóstico", reg_t_opts, index=0)

    df_s_scope = df_sidpol if reg_t_sel == "Todas las regiones (Nacional)" else df_sidpol[df_sidpol["region_nombre"] == reg_t_sel]

    full_s = (
        df_s_scope[(df_s_scope["anio"] >= yr_range[0]) & (df_s_scope["anio"] <= yr_range[1])]
        .groupby(["anio", "indicador_code", "indicador_nombre"], as_index=False)["valores"]
        .sum()
    )
    base_yr = int(yr_range[0])
    base_vals = full_s[full_s["anio"] == base_yr].set_index("indicador_code")["valores"].to_dict()
    full_s["indice_base"] = full_s.apply(
        lambda r: (r["valores"] / max(base_vals.get(r["indicador_code"], 1.0), 1.0)) * 100.0,
        axis=1,
    )

    c1, c2 = st.columns([1.35, 1.15])
    with c1:
        with st.container(border=True):
            render_html(
                f'<div class="panel-title">Crecimiento relativo por delito (Base {base_yr} = 100)</div>'
                f'<div class="panel-sub">{esc(reg_t_sel)} · Evolución {yr_range[0]}–{yr_range[1]} para detectar delitos de expansión acelerada</div>'
            )
            df_idx = full_s[full_s["indicador_code"].isin([9, 7, 3, 6, 4, 2])]
            fig_idx = px.line(
                df_idx,
                x="anio",
                y="indice_base",
                color="indicador_nombre",
                markers=True,
                labels={"anio": "Año", "indice_base": f"Índice ({base_yr} = 100)", "indicador_nombre": "Delito"},
            )
            fig_idx.add_hline(y=100, line_dash="dot", line_color="#94A3B8")
            fig_idx.update_layout(
                height=360,
                margin=dict(l=8, r=8, t=12, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                legend=dict(orientation="h", yanchor="top", y=-0.18),
                xaxis=dict(dtick=1, gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9"),
            )
            st.plotly_chart(fig_idx, width="stretch", config={"displayModeBar": False})

    with c2:
        with st.container(border=True):
            render_html(
                f'<div class="panel-title">Modelo Predictivo Ridge: Proyección 2026 y 2027</div>'
                f'<div class="panel-sub">{esc(reg_t_sel)} · Entrenado con años completos ({yr_range[0]}–{yr_range[1]}) vs. corte real Oct 2026</div>'
            )
            target_choices = ["Todos los delitos SIDPOL"] + [INDICADORES[c]["nombre_corto"] for c in SIDPOL_DELITO_CODES]
            sel_fc = st.selectbox("Serie a proyectar", target_choices, index=target_choices.index("Extorsión"))

            df_for_fc = df_s_scope if sel_fc == "Todos los delitos SIDPOL" else df_s_scope[df_s_scope["indicador_nombre"] == sel_fc]
            fc_df, fc_meta = forecast_crime_series(
                df_for_fc,
                value_col="valores",
                train_start_year=int(yr_range[0]),
                train_end_year=int(yr_range[1]),
            )

            if "tendencia_modelo" not in fc_df.columns or fc_meta.get("cierre_2026_est") is None:
                st.info("Selecciona una ventana histórica de al menos 3 años completos para entrenar el modelo predictivo Ridge.")
            else:
                fig_fc = go.Figure()
                hist = fc_df[fc_df["anio"] <= int(yr_range[1])]
                fig_fc.add_trace(
                    go.Scatter(
                        x=hist["anio"],
                        y=hist["real"],
                        mode="lines+markers",
                        name=f"Real anual ({yr_range[0]}–{yr_range[1]})",
                        line=dict(color="#2563EB", width=2.8),
                        marker=dict(size=7),
                    )
                )
                fig_fc.add_trace(
                    go.Scatter(
                        x=fc_df["anio"],
                        y=fc_df["tendencia_modelo"],
                        mode="lines+markers",
                        name="Tendencia / Proyección Ridge",
                        line=dict(color="#0D9488", width=2.2, dash="dash"),
                        marker=dict(size=6, symbol="diamond"),
                    )
                )
                if fc_meta.get("obs_2026_oct") is not None:
                    fig_fc.add_trace(
                        go.Scatter(
                            x=[2026],
                            y=[fc_meta["obs_2026_oct"]],
                            mode="markers+text",
                            name="Acumulado real Oct 2026",
                            marker=dict(size=10, color="#EF4444", symbol="star"),
                            text=[f"Oct 26: {fmt_int(fc_meta['obs_2026_oct'])}"],
                            textposition="bottom center",
                            textfont=dict(size=10, color="#DC2626"),
                        )
                    )
                fig_fc.update_layout(
                    height=255,
                    margin=dict(l=8, r=12, t=8, b=8),
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis=dict(dtick=1, gridcolor="#F1F5F9"),
                    yaxis=dict(gridcolor="#F1F5F9", rangemode="tozero"),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1, font=dict(size=10)),
                )
                st.plotly_chart(fig_fc, width="stretch", config={"displayModeBar": False})

                render_html(
                    f"""
                    <div class="focus-box" style="margin-top:0.25rem;">
                        <div class="focus-kicker">MÉTRICAS DEL MODELO RIDGE</div>
                        <div class="focus-main">
                            Cierre 2026 est.: {esc(fmt_int(fc_meta['cierre_2026_est'] or 0))} · Proyección 2027: {esc(fmt_int(fc_meta['proy_2027'] or 0))}
                        </div>
                        <div class="focus-note">
                            R² = {fc_meta['r2']:.3f} · MAE = {esc(fmt_int(fc_meta['mae']))} · Pendiente = {fc_meta['pendiente_anual']:+,.0f}/año.
                            Anualización lineal del corte Oct 2026 (×12/10): {esc(fmt_int(fc_meta['anualizado_2026'] or 0))}.
                        </div>
                    </div>
                    """
                )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    # Brecha de subregistro (Cifra Negra)
    with st.container(border=True):
        render_html(
            '<div class="panel-title">Análisis de brecha ("Cifra Negra"): Victimización ENAPRES (%) vs. Denuncias SIDPOL</div>'
            '<div class="panel-sub">Regiones con alta victimización declarada pero baja tasa de denuncia evidencian barreras de acceso o desconfianza institucional</div>'
        )
        vic_2025 = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 10) & (df_extra["anio"] == 2025)][
            ["region_code", "region_nombre", "macrorregion", "valores"]
        ].rename(columns={"valores": "victimizacion_pct"})
        den_2025 = (
            df_sidpol[df_sidpol["anio"] == 2025]
            .groupby("region_code", as_index=False)
            .agg(denuncias=("valores", "sum"), pob=("poblacion_proyectada", "max"))
        )
        den_2025["tasa_denuncias_100k"] = (den_2025["denuncias"] / den_2025["pob"].replace(0, np.nan)) * 100_000.0
        gap_df = vic_2025.merge(den_2025, on="region_code", how="inner")

        if not gap_df.empty:
            med_vic = float(gap_df["victimizacion_pct"].median())
            med_den = float(gap_df["tasa_denuncias_100k"].median())
            fig_gap = px.scatter(
                gap_df,
                x="tasa_denuncias_100k",
                y="victimizacion_pct",
                color="macrorregion",
                size="pob",
                size_max=36,
                text="region_nombre",
                labels={
                    "tasa_denuncias_100k": "Tasa de denuncias SIDPOL por 100 000 hab. (2025)",
                    "victimizacion_pct": "Victimización declarada ENAPRES (% · 2025)",
                    "macrorregion": "Macrorregión",
                },
            )
            fig_gap.update_traces(textposition="top center", textfont=dict(size=9.5))
            fig_gap.add_vline(x=med_den, line_dash="dot", line_color="#94A3B8")
            fig_gap.add_hline(y=med_vic, line_dash="dot", line_color="#94A3B8")
            fig_gap.update_layout(
                height=380,
                margin=dict(l=10, r=10, t=14, b=10),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis=dict(gridcolor="#F1F5F9"),
                yaxis=dict(gridcolor="#F1F5F9"),
            )
            st.plotly_chart(fig_gap, width="stretch", config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# PÁGINA 5: FUENTES DE DATOS
# ---------------------------------------------------------------------------
def render_fuentes(data: dict[str, Any]) -> None:
    df_indicators: pd.DataFrame = data["indicators"]
    df_regions: pd.DataFrame = data["regions"]
    df_news: pd.DataFrame = data["news"]
    df_audit: pd.DataFrame = data["audit"]

    render_html(
        """
        <div class="top-meta-row">
            <div class="breadcrumb-txt">ANÁLISIS DE SEGURIDAD CIUDADANA / FUENTES Y GOBERNANZA DE DATOS</div>
            <div class="status-pill">REPOSITORIO HÍBRIDO SQLITE + ROBOTS.TXT</div>
        </div>
        <div class="page-h1">Fuentes de datos, Web Scraping ético y diccionario oficial</div>
        <div class="page-subtitle">Arquitectura híbrida que integra el dataset abierto del MININTER con extracción web verificada y traducción completa de códigos policiales.</div>
        """
    )

    top_l, top_r = st.columns([1.7, 1.0])
    with top_l:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Repositorio Híbrido Consolidado (SQLite · data/seguridad_peru.db)</div>'
                '<div class="panel-sub">Tablas relacionales e integración mediante vista SQL <code>vw_seguridad_integrada</code> por llave común <code>dept_key</code></div>'
            )
            st.dataframe(pd.DataFrame(get_table_stats()), width="stretch", hide_index=True)

    with top_r:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Web Scraping Ético en Vivo</div>'
                '<div class="panel-sub">Verifica automáticamente <code>robots.txt</code>, aplica pausas respetuosas y actualiza las tablas web en SQLite.</div>'
            )
            if st.button("🔄 Ejecutar Web Scraping y verificar robots.txt", type="primary", width="stretch"):
                with st.spinner("Consultando robots.txt y extrayendo datos públicos con BeautifulSoup..."):
                    res = refresh_web_scraping_only()
                    load_core_data.clear()
                st.success(
                    f"Scraping actualizado: {res['web_contexto_rows']} departamentos y {res['web_noticias_rows']} noticias registradas."
                )
                st.rerun()
            render_html(
                """
                <div class="focus-box" style="margin-top:0.55rem;">
                    <div class="focus-kicker">LLAVE COMÚN DE INTEGRACIÓN</div>
                    <div class="focus-main">hechos_seguridad.dept_key = web_contexto_regional.dept_key</div>
                    <div class="focus-note">Une los 155 663 registros oficiales del MININTER con superficie, capital, densidad, IDH, ingreso familiar y noticias por departamento.</div>
                </div>
                """
            )

    st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

    tab_audit, tab_dict, tab_web, tab_news = st.tabs(
        [
            "🛡️ Bitácora ética (robots.txt)",
            "📖 Diccionario de códigos policiales",
            "🌐 Contexto territorial y económico (Scraping HTML)",
            "📰 Noticias de seguridad (Scraping)",
        ]
    )

    with tab_audit:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Auditoría de cumplimiento de robots.txt y extracción HTML</div>'
                '<div class="panel-sub">Cada ejecución registra el resultado de urllib.robotparser, estado HTTP y cantidad de registros extraídos</div>'
            )
            if not df_audit.empty:
                audit_show = df_audit.copy()
                audit_show["robots_permitido"] = audit_show["robots_permitido"].map({1: "✅ Permitido", 0: "⛔ Restringido"})
                st.dataframe(
                    audit_show.rename(
                        columns={
                            "fuente": "Fuente",
                            "robots_permitido": "robots.txt",
                            "http_status": "HTTP",
                            "registros_extraidos": "Registros",
                            "modo": "Modo",
                            "detalle": "Detalle",
                            "fecha_extraccion": "Timestamp UTC",
                        }
                    )[["Fuente", "robots.txt", "HTTP", "Registros", "Modo", "Detalle", "Timestamp UTC"]],
                    width="stretch",
                    hide_index=True,
                )

    with tab_dict:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Diccionario oficial de códigos INDICADOR (MININTER / PNP / INEI)</div>'
                '<div class="panel-sub">Busca cualquier código numérico del CSV (ej. 2, 7, 12, 30, 101) para consultar su significado oficial</div>'
            )
            search_q = st.text_input("Buscar por código, nombre o fuente (ej. extorsión, 12, SIDPOL, ENAPRES):", "")
            dshow = df_indicators.copy()
            if search_q.strip():
                q = search_q.strip().lower()
                dshow = dshow[
                    dshow["indicador_code"].astype(str).str.contains(q)
                    | dshow["nombre_corto"].str.lower().str.contains(q)
                    | dshow["descripcion"].str.lower().str.contains(q)
                    | dshow["fuente_oficial"].str.lower().str.contains(q)
                    | dshow["grupo"].str.lower().str.contains(q)
                ]
            st.dataframe(
                dshow.rename(
                    columns={
                        "indicador_code": "Código",
                        "nombre_corto": "Nombre corto",
                        "descripcion": "Descripción oficial",
                        "grupo": "Categoría",
                        "fuente_oficial": "Fuente",
                        "total_registros": "Filas CSV",
                        "anio_min": "Desde",
                        "anio_max": "Hasta",
                    }
                )[["Código", "Nombre corto", "Descripción oficial", "Categoría", "Fuente", "Filas CSV", "Desde", "Hasta"]],
                width="stretch",
                hide_index=True,
            )
            csv_bytes = dshow.to_csv(index=False).encode("utf-8-sig")
            st.download_button(
                "⬇️ Descargar diccionario decodificado (CSV)",
                data=csv_bytes,
                file_name="diccionario_codigos_seguridad_peru.csv",
                mime="text/csv",
            )

    with tab_web:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Datos territoriales y socioeconómicos extraídos mediante Web Scraping (BeautifulSoup)</div>'
                '<div class="panel-sub">Unidos a las 26 regiones del dataset MININTER mediante la llave común <code>dept_key</code></div>'
            )
            st.dataframe(
                df_regions.rename(
                    columns={
                        "region_code": "UBIGEO Reg.",
                        "region_nombre": "Región (MININTER)",
                        "dept_key": "Llave común",
                        "macrorregion": "Macrorregión",
                        "capital": "Capital (Web)",
                        "superficie_km2": "Superficie km² (Web)",
                        "densidad_web": "Densidad (hab/km²)",
                        "idh_web": "IDH (Web)",
                        "ingreso_familiar_soles": "Ingreso Fam. S/ (Web)",
                    }
                )[["UBIGEO Reg.", "Región (MININTER)", "Llave común", "Macrorregión", "Capital (Web)", "Superficie km² (Web)", "Densidad (hab/km²)", "IDH (Web)", "Ingreso Fam. S/ (Web)"]],
                width="stretch",
                hide_index=True,
            )

    with tab_news:
        with st.container(border=True):
            render_html(
                '<div class="panel-title">Titulares recientes de seguridad ciudadana extraídos de la web</div>'
                '<div class="panel-sub">Clasificación automática de texto no estructurado por región y delito probable</div>'
            )
            if not df_news.empty:
                st.dataframe(
                    df_news.rename(
                        columns={
                            "fecha_publicacion": "Fecha",
                            "region_detectada": "Región detectada",
                            "delito_detectado": "Delito detectado",
                            "titular": "Titular",
                            "fuente": "Fuente web",
                        }
                    )[["Fecha", "Región detectada", "Delito detectado", "Titular", "Fuente web"]],
                    width="stretch",
                    hide_index=True,
                )
            else:
                st.info("No hay noticias almacenadas actualmente. Pulsa 'Ejecutar Web Scraping' para extraer titulares recientes.")


# ---------------------------------------------------------------------------
# Punto de entrada principal
# ---------------------------------------------------------------------------
def main() -> None:
    inject_custom_css()
    ensure_database()
    page = render_sidebar()
    data = load_core_data()

    if page == "Resumen":
        render_resumen(data)
    elif page == "Tipos de delito":
        render_tipos_delito(data)
    elif page == "Regiones":
        render_regiones(data)
    elif page == "Tendencias":
        render_tendencias(data)
    else:
        render_fuentes(data)


if __name__ == "__main__":
    main()
