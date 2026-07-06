"""
InsightFlow — Analytics MCP Server
Tools: compute_trends, run_stats, moving_average, top_n, growth_rate, correlation
"""
from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Any
from config import DATA_DIR


def _load(filename: str) -> pd.DataFrame | None:
    p = DATA_DIR / filename
    if not p.exists():
        return None
    df = pd.read_csv(p)
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def compute_trends(filename: str, metric: str, freq: str = "W",
                   date_from: str | None = None, date_to: str | None = None) -> dict[str, Any]:
    """Compute time-series trend for a numeric metric. freq: D/W/M."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    if metric not in df.columns:
        return {"error": f"Column '{metric}' not in dataset."}
    if "date" not in df.columns:
        return {"error": "No 'date' column found."}

    if date_from:
        df = df[df["date"] >= pd.Timestamp(date_from)]
    if date_to:
        df = df[df["date"] <= pd.Timestamp(date_to)]

    ts = df.groupby(pd.Grouper(key="date", freq=freq))[metric].sum()
    pct_change = ts.pct_change().dropna()
    trend_direction = "upward" if pct_change.tail(4).mean() > 0 else "downward"
    peak_date = str(ts.idxmax().date())
    trough_date = str(ts.idxmin().date())

    return {
        "status": "ok",
        "metric": metric,
        "frequency": freq,
        "trend_direction": trend_direction,
        "avg_period_growth_pct": round(pct_change.mean() * 100, 2),
        "peak_date": peak_date,
        "peak_value": round(float(ts.max()), 2),
        "trough_date": trough_date,
        "trough_value": round(float(ts.min()), 2),
        "series": [{"period": str(k.date()), "value": round(float(v), 2)}
                   for k, v in ts.items() if not np.isnan(v)],
    }


def run_stats(filename: str, metric: str, group_by: str | None = None) -> dict[str, Any]:
    """Descriptive statistics for a metric, optionally grouped."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    if metric not in df.columns:
        return {"error": f"Column '{metric}' not in dataset."}

    if group_by and group_by in df.columns:
        result = {}
        for grp, sub in df.groupby(group_by):
            s = sub[metric].describe()
            result[str(grp)] = {k: round(float(v), 2) for k, v in s.items()}
        return {"status": "ok", "grouped_stats": result}

    s = df[metric].describe()
    return {"status": "ok", "stats": {k: round(float(v), 2) for k, v in s.items()},
            "skewness": round(float(df[metric].skew()), 3),
            "kurtosis": round(float(df[metric].kurt()), 3)}


def moving_average(filename: str, metric: str, windows: list[int] | None = None) -> dict[str, Any]:
    """Compute multiple moving averages for trend smoothing."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    if metric not in df.columns:
        return {"error": f"Column '{metric}' not in dataset."}

    windows = windows or [7, 14, 30]
    ts = df.groupby("date")[metric].sum().sort_index() if "date" in df.columns else df[metric]
    result = {}
    for w in windows:
        ma = ts.rolling(w).mean().dropna()
        result[f"MA{w}"] = [{"period": str(k.date()) if hasattr(k, "date") else str(k),
                              "value": round(float(v), 2)} for k, v in ma.items()]
    return {"status": "ok", "metric": metric, "moving_averages": result}


def top_n(filename: str, metric: str, group_by: str,
          n: int = 5, ascending: bool = False) -> dict[str, Any]:
    """Return top-N groups ranked by metric total."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    ranked = (df.groupby(group_by)[metric].sum()
               .sort_values(ascending=ascending)
               .head(n)
               .reset_index())
    ranked.columns = [group_by, "total"]
    return {"status": "ok", "top_n": ranked.to_dict(orient="records")}


def growth_rate(filename: str, metric: str, period1_start: str, period1_end: str,
                period2_start: str, period2_end: str) -> dict[str, Any]:
    """Compare metric sum between two date periods and return growth %."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    if "date" not in df.columns:
        return {"error": "No date column."}

    p1 = df[(df["date"] >= period1_start) & (df["date"] <= period1_end)][metric].sum()
    p2 = df[(df["date"] >= period2_start) & (df["date"] <= period2_end)][metric].sum()
    growth = ((p2 - p1) / p1 * 100) if p1 != 0 else 0

    return {
        "status": "ok",
        "metric": metric,
        "period1_total": round(float(p1), 2),
        "period2_total": round(float(p2), 2),
        "growth_pct": round(float(growth), 2),
        "direction": "up" if growth > 0 else "down",
    }


def correlation(filename: str, metric_a: str, metric_b: str) -> dict[str, Any]:
    """Pearson correlation between two numeric columns."""
    df = _load(filename)
    if df is None:
        return {"error": f"{filename} not found."}
    for m in [metric_a, metric_b]:
        if m not in df.columns:
            return {"error": f"Column '{m}' not found."}
    r = df[[metric_a, metric_b]].corr().iloc[0, 1]
    strength = ("strong" if abs(r) > 0.7 else "moderate" if abs(r) > 0.4 else "weak")
    direction = "positive" if r > 0 else "negative"
    return {"status": "ok", "pearson_r": round(float(r), 4),
            "strength": strength, "direction": direction}


TOOLS = {
    "compute_trends": compute_trends,
    "run_stats": run_stats,
    "moving_average": moving_average,
    "top_n": top_n,
    "growth_rate": growth_rate,
    "correlation": correlation,
}


def handle_tool_call(tool_name: str, params: dict) -> dict:
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}
    try:
        return TOOLS[tool_name](**params)
    except Exception as e:
        return {"error": str(e)}
