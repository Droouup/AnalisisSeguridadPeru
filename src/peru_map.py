"""Componente de mapa territorial del Perú para Plotly (coroplético + esquema ejecutivo).

Soporta:
1. GeoJSON oficial simplificado de departamentos del Perú (`data/peru_departamentos.geojson`)
   si está presente.
2. Fallback geográfico estilizado con contornos vectoriales del Perú y marcadores
   numerados (1, 2, 3, 4) fiel al diseño del Observatorio Académico.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

GEOJSON_PATH = Path(__file__).resolve().parent.parent / "data" / "peru_departamentos.geojson"

# Silueta estilizada limpia del contorno del Perú (lon, lat) para respaldo sin GeoJSON
PERU_OUTLINE_LON = [
    -81.33, -80.40, -79.96, -79.10, -78.20, -77.70, -76.20, -75.20, -73.90, -72.80,
    -71.40, -70.00, -69.95, -70.45, -70.95, -71.50, -70.65, -69.60, -68.67, -69.10,
    -69.55, -69.85, -70.40, -71.40, -72.50, -73.80, -75.10, -76.30, -77.15, -77.80,
    -78.65, -79.45, -80.40, -81.10, -81.33,
]
PERU_OUTLINE_LAT = [
    -4.68, -3.45, -3.95, -4.45, -3.05, -2.90, -2.55, -0.10, -0.60, -2.40,
    -3.75, -4.22, -5.80, -7.25, -8.35, -9.45, -10.95, -11.95, -12.50, -14.20,
    -15.60, -17.30, -18.34, -17.65, -16.80, -16.15, -15.30, -14.05, -12.15, -10.70,
    -9.05, -7.65, -6.25, -5.10, -4.68,
]


def load_peru_geojson() -> dict[str, Any] | None:
    if not GEOJSON_PATH.exists():
        return None
    try:
        with open(GEOJSON_PATH, "r", encoding="utf-8") as fp:
            data = json.load(fp)
        if data.get("type") == "FeatureCollection" and data.get("features"):
            return data
    except Exception:
        return None
    return None


def _detect_geojson_name_prop(geojson: dict[str, Any]) -> str:
    props = geojson["features"][0].get("properties", {})
    for candidate in ("NOMBDEP", "FIRST_NOMB", "NAME_1", "DEPARTAMEN", "name", "departamento"):
        if candidate in props:
            return candidate
    return next(iter(props.keys()), "NOMBDEP")


def build_peru_summary_map(
    df_regions: pd.DataFrame,
    value_col: str = "valores",
    title_metric: str = "Registros",
    height: int = 245,
) -> go.Figure:
    """Construye el mapa compacto del Perú estilo ejecutivo con top 4 badges numerados."""
    # Agrupar por geojson_name (Lima Metropolitana + Lima Provincias suman en el polígono LIMA)
    agg_geo = (
        df_regions.groupby("geojson_name", as_index=False)
        .agg(
            valor=(value_col, "sum"),
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            etiqueta=("region_nombre", lambda s: "Lima" if any("Lima" in x for x in s) else s.iloc[0]),
        )
        .sort_values("valor", ascending=False)
        .reset_index(drop=True)
    )

    top4 = df_regions.sort_values(value_col, ascending=False).head(4).reset_index(drop=True)
    geojson = load_peru_geojson()

    fig = go.Figure()

    if geojson is not None:
        prop_key = _detect_geojson_name_prop(geojson)
        # Normalizar propiedades del GeoJSON para match exacto
        for feat in geojson["features"]:
            raw = str(feat["properties"].get(prop_key, "")).upper().strip()
            raw = (
                raw.replace("Á", "A")
                .replace("É", "E")
                .replace("Í", "I")
                .replace("Ó", "O")
                .replace("Ú", "U")
            )
            feat["properties"]["_MATCH_NAME"] = raw

        fig.add_trace(
            go.Choropleth(
                geojson=geojson,
                locations=agg_geo["geojson_name"],
                featureidkey="properties._MATCH_NAME",
                z=agg_geo["valor"],
                text=agg_geo["etiqueta"],
                colorscale=[
                    [0.0, "#E8EDF5"],
                    [0.15, "#BFDBFE"],
                    [0.45, "#60A5FA"],
                    [0.75, "#2563EB"],
                    [1.0, "#1E40AF"],
                ],
                marker_line_color="#FFFFFF",
                marker_line_width=0.9,
                showscale=False,
                hovertemplate="<b>%{text}</b><br>" + title_metric + ": %{z:,.0f}<extra></extra>",
            )
        )
        # Badges numerados 1, 2, 3, 4 en las principales regiones
        fig.add_trace(
            go.Scattergeo(
                lat=top4["lat"],
                lon=top4["lon"],
                mode="markers+text",
                marker=dict(size=18, color="#1D4ED8", line=dict(color="#FFFFFF", width=1.6)),
                text=[str(i + 1) for i in range(len(top4))],
                textfont=dict(color="#FFFFFF", size=10, family="Inter, sans-serif"),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.update_geos(
            fitbounds="locations",
            visible=False,
            bgcolor="rgba(0,0,0,0)",
            projection_type="mercator",
        )
        fig.add_annotation(
            x=0.14,
            y=0.26,
            xref="paper",
            yref="paper",
            text="<i>Océano<br>Pacífico</i>",
            showarrow=False,
            font=dict(size=9, color="#94A3B8"),
            align="center",
        )
    else:
        # Respaldo vectorial limpio si no se descargó el GeoJSON
        fig.add_trace(
            go.Scatter(
                x=PERU_OUTLINE_LON,
                y=PERU_OUTLINE_LAT,
                fill="toself",
                fillcolor="#EBF0F7",
                line=dict(color="#CBD5E1", width=1.3),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        max_v = max(float(df_regions[value_col].max()), 1.0)
        sizes = 10 + 22 * np.sqrt(df_regions[value_col].clip(lower=0) / max_v)
        fig.add_trace(
            go.Scatter(
                x=df_regions["lon"],
                y=df_regions["lat"],
                mode="markers",
                marker=dict(
                    size=sizes,
                    color=df_regions[value_col],
                    colorscale=[[0.0, "#BFDBFE"], [0.5, "#3B82F6"], [1.0, "#1E40AF"]],
                    line=dict(color="#FFFFFF", width=1.2),
                    opacity=0.92,
                ),
                text=df_regions["region_nombre"],
                customdata=df_regions[value_col],
                hovertemplate="<b>%{text}</b><br>" + title_metric + ": %{customdata:,.1f}<extra></extra>",
                showlegend=False,
            )
        )
        fig.add_trace(
            go.Scatter(
                x=top4["lon"],
                y=top4["lat"],
                mode="markers+text",
                marker=dict(size=18, color="#1D4ED8", line=dict(color="#FFFFFF", width=1.5)),
                text=[str(i + 1) for i in range(len(top4))],
                textfont=dict(color="#FFFFFF", size=10),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        fig.add_annotation(
            x=-79.8,
            y=-14.2,
            text="<i>Océano<br>Pacífico</i>",
            showarrow=False,
            font=dict(size=9, color="#94A3B8"),
        )
        fig.update_xaxes(visible=False, range=[-82.0, -68.0], fixedrange=True)
        fig.update_yaxes(visible=False, range=[-18.8, 0.3], scaleanchor="x", scaleratio=1, fixedrange=True)

    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=4, b=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def build_peru_detailed_map(
    df_regions: pd.DataFrame,
    value_col: str,
    metric_label: str,
    color_scale: str = "Blues",
    height: int = 440,
) -> go.Figure:
    """Mapa coroplético completo del Perú para la pestaña de análisis regional."""
    agg_geo = (
        df_regions.groupby("geojson_name", as_index=False)
        .agg(
            valor=(value_col, "mean" if "tasa" in value_col or "indice" in value_col else "sum"),
            lat=("lat", "mean"),
            lon=("lon", "mean"),
            etiqueta=("region_nombre", lambda s: "Lima (Metro + Prov.)" if len(s) > 1 else s.iloc[0]),
        )
    )
    geojson = load_peru_geojson()
    fig = go.Figure()

    if geojson is not None:
        prop_key = _detect_geojson_name_prop(geojson)
        for feat in geojson["features"]:
            raw = str(feat["properties"].get(prop_key, "")).upper().strip()
            raw = (
                raw.replace("Á", "A")
                .replace("É", "E")
                .replace("Í", "I")
                .replace("Ó", "O")
                .replace("Ú", "U")
            )
            feat["properties"]["_MATCH_NAME"] = raw

        fig.add_trace(
            go.Choropleth(
                geojson=geojson,
                locations=agg_geo["geojson_name"],
                featureidkey="properties._MATCH_NAME",
                z=agg_geo["valor"],
                text=agg_geo["etiqueta"],
                colorscale=color_scale,
                marker_line_color="#FFFFFF",
                marker_line_width=1.0,
                colorbar=dict(
                    title=dict(text=metric_label, font=dict(size=11)),
                    thickness=12,
                    len=0.75,
                ),
                hovertemplate="<b>%{text}</b><br>" + metric_label + ": %{z:,.1f}<extra></extra>",
            )
        )
        fig.update_geos(fitbounds="locations", visible=False, bgcolor="rgba(0,0,0,0)", projection_type="mercator")
    else:
        fig.add_trace(
            go.Scatter(
                x=PERU_OUTLINE_LON,
                y=PERU_OUTLINE_LAT,
                fill="toself",
                fillcolor="#F1F5F9",
                line=dict(color="#CBD5E1", width=1.4),
                hoverinfo="skip",
                showlegend=False,
            )
        )
        max_v = max(float(df_regions[value_col].max()), 1.0)
        sizes = 12 + 30 * np.sqrt(df_regions[value_col].clip(lower=0) / max_v)
        fig.add_trace(
            go.Scatter(
                x=df_regions["lon"],
                y=df_regions["lat"],
                mode="markers+text",
                marker=dict(
                    size=sizes,
                    color=df_regions[value_col],
                    colorscale=color_scale,
                    showscale=True,
                    colorbar=dict(title=metric_label, thickness=12),
                    line=dict(color="#FFFFFF", width=1.2),
                ),
                text=df_regions["region_nombre"],
                textposition="top center",
                textfont=dict(size=9, color="#334155"),
                customdata=df_regions[value_col],
                hovertemplate="<b>%{text}</b><br>" + metric_label + ": %{customdata:,.1f}<extra></extra>",
                showlegend=False,
            )
        )
        fig.update_xaxes(visible=False, range=[-82.0, -68.0])
        fig.update_yaxes(visible=False, range=[-18.8, 0.3], scaleanchor="x", scaleratio=1)

    fig.update_layout(
        height=height,
        margin=dict(l=0, r=0, t=10, b=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig
