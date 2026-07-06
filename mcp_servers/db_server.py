"""
InsightFlow — DB MCP Server
Exposes tools: load_csv, query_table, list_datasets, get_schema
"""
from __future__ import annotations
import json
import pandas as pd
from pathlib import Path
from typing import Any
from config import DATA_DIR


def load_csv(filename: str) -> dict[str, Any]:
    """Load a CSV dataset and return summary + first rows."""
    path = DATA_DIR / filename
    if not path.exists():
        return {"error": f"File {filename} not found. Run: python scripts/generate_data.py"}
    df = pd.read_csv(path)
    return {
        "status": "ok",
        "filename": filename,
        "rows": len(df),
        "columns": list(df.columns),
        "dtypes": {c: str(t) for c, t in df.dtypes.items()},
        "preview": df.head(5).to_dict(orient="records"),
        "numeric_summary": df.describe().to_dict(),
    }


def query_table(filename: str, filters: dict | None = None,
                group_by: str | None = None, agg: str = "sum",
                date_from: str | None = None, date_to: str | None = None,
                limit: int = 500) -> dict[str, Any]:
    """Query a dataset with optional filters, groupby, and date range."""
    path = DATA_DIR / filename
    if not path.exists():
        return {"error": f"File {filename} not found."}
    df = pd.read_csv(path)

    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
        if date_from:
            df = df[df["date"] >= pd.Timestamp(date_from)]
        if date_to:
            df = df[df["date"] <= pd.Timestamp(date_to)]

    if filters:
        for col, val in filters.items():
            if col in df.columns:
                df = df[df[col] == val]

    if group_by and group_by in df.columns:
        num_cols = df.select_dtypes(include="number").columns.tolist()
        agg_fn = {"sum": "sum", "mean": "mean", "max": "max", "min": "min"}.get(agg, "sum")
        df = df.groupby(group_by)[num_cols].agg(agg_fn).reset_index()

    df = df.head(limit)
    if "date" in df.columns:
        df["date"] = df["date"].astype(str)

    return {
        "status": "ok",
        "rows_returned": len(df),
        "data": df.to_dict(orient="records"),
    }


def list_datasets() -> dict[str, Any]:
    """List all available datasets."""
    files = list(DATA_DIR.glob("*.csv")) + list(DATA_DIR.glob("*.json"))
    result = []
    for f in sorted(files):
        size_kb = round(f.stat().st_size / 1024, 1)
        result.append({"name": f.name, "size_kb": size_kb})
    return {"datasets": result, "count": len(result)}


def get_schema(filename: str) -> dict[str, Any]:
    """Get column schema and sample values for a dataset."""
    path = DATA_DIR / filename
    if not path.exists():
        return {"error": f"{filename} not found."}
    df = pd.read_csv(path, nrows=200)
    schema = {}
    for col in df.columns:
        dtype = str(df[col].dtype)
        unique_count = df[col].nunique()
        sample = df[col].dropna().head(5).tolist()
        schema[col] = {"dtype": dtype, "unique_values": unique_count, "sample": sample}
    return {"filename": filename, "schema": schema}


# ── MCP tool registry ────────────────────────────────────────────────────────
TOOLS = {
    "load_csv": load_csv,
    "query_table": query_table,
    "list_datasets": list_datasets,
    "get_schema": get_schema,
}


def handle_tool_call(tool_name: str, params: dict) -> dict:
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}
    try:
        return TOOLS[tool_name](**params)
    except Exception as e:
        return {"error": str(e)}
