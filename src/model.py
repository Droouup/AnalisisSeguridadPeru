"""Modelado analítico y predictivo de riesgo ciudadano en el Perú.

Incluye dos modelos complementarios basados en scikit-learn:
1. Índice Compuesto de Riesgo Ciudadano (0-100) + Segmentación K-Means (k=4)
   que integra tasas delictivas (SIDPOL), homicidios (CEIC), victimización (ENAPRES)
   y densidad territorial (Web Scraping) para priorizar regiones.
2. Modelo de Pronóstico Temporal (Regresión Ridge con tendencia regularizada)
   sobre series anuales completas (2018-2025) para proyectar el cierre anual 2026
   (comparándolo con el corte parcial de Octubre 2026) y estimar 2027.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score, silhouette_score
from sklearn.preprocessing import MinMaxScaler, StandardScaler


def compute_regional_risk_model(
    df_sidpol: pd.DataFrame,
    df_extra: pd.DataFrame,
    target_year: int = 2024,
    custom_weights: dict[str, float] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Calcula el Índice Compuesto de Riesgo (0-100) y aplica Clustering K-Means por región."""
    # Usar último año completo disponible si target_year supera 2025
    eval_year = min(int(target_year), 2025)
    sub_s = df_sidpol[df_sidpol["anio"] == eval_year].copy()
    if sub_s.empty:
        eval_year = int(df_sidpol["anio"].max())
        sub_s = df_sidpol[df_sidpol["anio"] == eval_year].copy()

    # Pivotear tasas por 100k hab. por region_code y unir metadatos sin producto cartesiano
    meta_cols = [
        "region_code",
        "region_nombre",
        "macrorregion",
        "geojson_name",
        "dept_key",
        "poblacion_proyectada",
        "superficie_km2",
        "idh_web",
        "ingreso_familiar_soles",
        "densidad_poblacional_km2",
    ]
    reg_meta = sub_s[meta_cols].drop_duplicates(subset=["region_code"]).reset_index(drop=True)
    rates_piv = (
        sub_s.pivot_table(
            index="region_code",
            columns="indicador_code",
            values="tasa_100k",
            aggfunc="mean",
        )
        .reset_index()
    )
    piv = reg_meta.merge(rates_piv, on="region_code", how="left")

    # Total denuncias y tasa total SIDPOL
    totals = (
        sub_s.groupby("region_code", as_index=False)
        .agg(total_denuncias=("valores", "sum"))
    )
    piv = piv.merge(totals, on="region_code", how="left")
    piv["tasa_total_100k"] = (piv["total_denuncias"] / piv["poblacion_proyectada"].replace(0, np.nan)) * 100_000.0

    # Extraer tasas clave (0 si no hay registro)
    piv["tasa_patrimonio"] = piv.get(2, pd.Series(0.0, index=piv.index)).fillna(0.0)
    piv["tasa_violencia_fam"] = (
        piv.get(3, pd.Series(0.0, index=piv.index)).fillna(0.0)
        + piv.get(4, pd.Series(0.0, index=piv.index)).fillna(0.0)
        + piv.get(5, pd.Series(0.0, index=piv.index)).fillna(0.0)
    )
    piv["tasa_extorsion"] = piv.get(7, pd.Series(0.0, index=piv.index)).fillna(0.0)
    piv["tasa_informatico"] = piv.get(9, pd.Series(0.0, index=piv.index)).fillna(0.0)

    # Enriquecer con Homicidios (IND 30, CEIC) y Victimización (IND 10, ENAPRES) del año más cercano <= eval_year
    hom_year = 2024
    vic_year = min(eval_year, 2025)
    if not df_extra.empty:
        df_hom = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 30)]
        if not df_hom.empty:
            hom_year = int(df_hom[df_hom["anio"] <= eval_year]["anio"].max() if (df_hom["anio"] <= eval_year).any() else df_hom["anio"].max())
            hom_sub = df_hom[df_hom["anio"] == hom_year][["region_code", "tasa_100k"]].rename(
                columns={"tasa_100k": "tasa_homicidios"}
            )
            piv = piv.merge(hom_sub, on="region_code", how="left")

        df_vic = df_extra[(df_extra["ambito"] == 1) & (df_extra["indicador_code"] == 10)]
        if not df_vic.empty:
            vic_year = int(df_vic[df_vic["anio"] <= eval_year]["anio"].max() if (df_vic["anio"] <= eval_year).any() else df_vic["anio"].max())
            vic_sub = df_vic[df_vic["anio"] == vic_year][["region_code", "valores"]].rename(
                columns={"valores": "pct_victimizacion"}
            )
            piv = piv.merge(vic_sub, on="region_code", how="left")

    if "tasa_homicidios" not in piv.columns:
        piv["tasa_homicidios"] = 0.0
    if "pct_victimizacion" not in piv.columns:
        piv["pct_victimizacion"] = piv["pct_victimizacion"] if "pct_victimizacion" in piv.columns else 20.0

    piv["tasa_homicidios"] = piv["tasa_homicidios"].fillna(piv["tasa_homicidios"].median())
    piv["pct_victimizacion"] = piv["pct_victimizacion"].fillna(piv["pct_victimizacion"].median())
    piv["log_densidad"] = np.log1p(piv["densidad_poblacional_km2"].fillna(10.0).clip(lower=0))

    # Normalización Min-Max (0 a 100) y pesos analíticos transparentes (personalizables en simulador)
    default_weights = {
        "tasa_patrimonio": 0.25,
        "tasa_extorsion": 0.22,
        "tasa_homicidios": 0.20,
        "tasa_violencia_fam": 0.15,
        "pct_victimizacion": 0.10,
        "tasa_informatico": 0.05,
        "log_densidad": 0.03,
    }
    if custom_weights:
        merged = {k: max(0.0, float(custom_weights.get(k, v))) for k, v in default_weights.items()}
        total_w = sum(merged.values())
        feature_weights = {k: (v / total_w) for k, v in merged.items()} if total_w > 0 else default_weights
    else:
        feature_weights = default_weights
    feat_cols = list(feature_weights.keys())
    scaler_mm = MinMaxScaler(feature_range=(0, 100))
    norm_vals = scaler_mm.fit_transform(piv[feat_cols].fillna(0.0))

    risk_score = np.zeros(len(piv))
    for idx, col in enumerate(feat_cols):
        risk_score += norm_vals[:, idx] * feature_weights[col]
    piv["indice_riesgo"] = np.round(risk_score, 1)

    # Clustering K-Means (k=4) sobre las 6 dimensiones delictivas y de victimización (sin sesgo extremo de área)
    cluster_cols = [
        "tasa_patrimonio",
        "tasa_extorsion",
        "tasa_homicidios",
        "tasa_violencia_fam",
        "pct_victimizacion",
        "tasa_informatico",
    ]
    scaler_std = StandardScaler()
    X_std = scaler_std.fit_transform(piv[cluster_cols].fillna(0.0))
    k = min(4, len(piv))
    km = KMeans(n_clusters=k, random_state=42, n_init=30)
    raw_labels = km.fit_predict(X_std)
    sil = float(silhouette_score(X_std, raw_labels)) if len(set(raw_labels)) > 1 else 0.0

    # Ordenar clústeres de mayor a menor índice de riesgo medio
    piv["_raw_cluster"] = raw_labels
    order = (
        piv.groupby("_raw_cluster")["indice_riesgo"]
        .mean()
        .sort_values(ascending=False)
        .index.tolist()
    )
    cluster_labels = [
        "C1 · Presión Crítica",
        "C2 · Alta Incidencia",
        "C3 · Riesgo Intermedio",
        "C4 · Menor Incidencia",
    ]
    cluster_map = {cid: cluster_labels[min(i, 3)] for i, cid in enumerate(order)}
    piv["cluster_kmeans"] = piv["_raw_cluster"].map(cluster_map)

    # Nivel de riesgo estrictamente monotónico por umbrales del Índice Compuesto (0-100)
    def _risk_tier(score: float) -> str:
        if score >= 52.0:
            return "Crítico"
        if score >= 38.0:
            return "Alto"
        if score >= 25.0:
            return "Moderado"
        return "Bajo"

    tier_colors = {
        "Crítico": "#DC2626",
        "Alto": "#EA580C",
        "Moderado": "#2563EB",
        "Bajo": "#0D9488",
    }
    piv["nivel_riesgo"] = piv["indice_riesgo"].map(_risk_tier)
    piv["color_riesgo"] = piv["nivel_riesgo"].map(tier_colors)
    piv = piv.drop(columns=["_raw_cluster"]).sort_values("indice_riesgo", ascending=False).reset_index(drop=True)
    piv["ranking_riesgo"] = np.arange(1, len(piv) + 1)

    meta = {
        "anio_evaluado": eval_year,
        "anio_homicidios": hom_year,
        "anio_victimizacion": vic_year,
        "silhouette_score": round(sil, 3),
        "n_clusters": k,
        "weights": feature_weights,
    }
    return piv, meta


def forecast_crime_series(
    df_series: pd.DataFrame,
    value_col: str = "valores",
    train_start_year: int = 2018,
    train_end_year: int = 2025,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Ajusta un modelo Ridge sobre años completos (train_start_year-train_end_year) y proyecta 2026 y 2027.

    Nota metodológica: el dataset tiene corte parcial a Octubre 2026 (~10 meses),
    por lo que entrenamos con años completos y comparamos la proyección 2026 con
    el acumulado real a octubre.
    """
    agg = (
        df_series.groupby("anio", as_index=False)[value_col]
        .sum()
        .sort_values("anio")
    )
    train = agg[(agg["anio"] >= train_start_year) & (agg["anio"] <= train_end_year)].copy()
    if len(train) < 3:
        return agg, {"r2": 0.0, "mae": 0.0, "pendiente_anual": 0.0, "cierre_2026_est": None, "proy_2027": None, "obs_2026_oct": None, "anualizado_2026": None}

    t0 = int(train["anio"].min())
    X_train = (train["anio"].to_numpy() - t0).reshape(-1, 1)
    y_train = train[value_col].to_numpy(dtype=float)

    # Modelo lineal regularizado Ridge (estable en series cortas anuales)
    model = Ridge(alpha=1.0)
    model.fit(X_train, y_train)
    y_hat_train = np.maximum(model.predict(X_train), 0.0)

    r2 = float(r2_score(y_train, y_hat_train))
    mae = float(mean_absolute_error(y_train, y_hat_train))

    future_years = np.array([2026, 2027])
    X_fut = (future_years - t0).reshape(-1, 1)
    y_fut = np.maximum(model.predict(X_fut), 0.0)

    # Estimación anualizada del corte parcial de octubre 2026 (10 meses -> factor 12/10)
    obs_2026 = agg.loc[agg["anio"] == 2026, value_col]
    obs_2026_val = float(obs_2026.iloc[0]) if not obs_2026.empty else None
    anualizado_2026 = (obs_2026_val * 12.0 / 10.0) if obs_2026_val is not None else None

    rows = []
    for yr, val, pred in zip(train["anio"].to_numpy(), y_train, y_hat_train):
        rows.append({"anio": int(yr), "real": float(val), "tendencia_modelo": float(pred), "tipo": "Histórico completo"})
    rows.append(
        {
            "anio": 2026,
            "real": obs_2026_val,
            "tendencia_modelo": float(y_fut[0]),
            "anualizado_oct": anualizado_2026,
            "tipo": "Corte Oct 2026 + Proyección",
        }
    )
    rows.append(
        {
            "anio": 2027,
            "real": None,
            "tendencia_modelo": float(y_fut[1]),
            "anualizado_oct": None,
            "tipo": "Proyección 2027",
        }
    )

    out_df = pd.DataFrame(rows)
    slope = float(model.coef_[0])
    metrics = {
        "r2": round(r2, 3),
        "mae": round(mae, 1),
        "pendiente_anual": round(slope, 1),
        "obs_2026_oct": obs_2026_val,
        "anualizado_2026": round(anualizado_2026, 0) if anualizado_2026 is not None else None,
        "cierre_2026_est": round(float(y_fut[0]), 0),
        "proy_2027": round(float(y_fut[1]), 0),
    }
    return out_df, metrics
