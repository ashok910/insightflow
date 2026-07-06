"""
InsightFlow — Data Ingestor Agent
Skill: pulls, validates, and caches business datasets via the DB MCP server.
"""
from __future__ import annotations
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from mcp_servers.db_server import load_csv, list_datasets, query_table, get_schema
from typing import Any
import pandas as pd
from pathlib import Path
from config import DATA_DIR


AGENT_NAME = "DataIngestorAgent"
AGENT_DESCRIPTION = (
    "Responsible for discovering, loading, and validating business datasets. "
    "Returns clean summaries and previews ready for analysis."
)


class DataIngestorAgent:
    """ADK-compatible agent that ingests and validates data."""

    def __init__(self):
        self.name = AGENT_NAME
        self.cache: dict[str, Any] = {}

    # ── Skills ───────────────────────────────────────────────────────────────

    def skill_discover_datasets(self) -> dict[str, Any]:
        """List all available datasets."""
        return list_datasets()

    def skill_load_dataset(self, filename: str) -> dict[str, Any]:
        """Load and validate a dataset, returning summary + quality report."""
        result = load_csv(filename)
        if "error" in result:
            return result

        # Quality check
        df = pd.read_csv(DATA_DIR / filename)
        quality = {
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "null_counts": df.isnull().sum().to_dict(),
            "null_pct": (df.isnull().mean() * 100).round(2).to_dict(),
            "duplicate_rows": int(df.duplicated().sum()),
        }
        result["quality_report"] = quality
        self.cache[filename] = df
        return result

    def skill_get_date_range(self, filename: str) -> dict[str, Any]:
        """Return the date range present in a dataset."""
        df = self.cache.get(filename) or pd.read_csv(DATA_DIR / filename)
        if "date" not in df.columns:
            return {"error": "No date column found."}
        df["date"] = pd.to_datetime(df["date"])
        return {
            "min_date": str(df["date"].min().date()),
            "max_date": str(df["date"].max().date()),
            "total_days": (df["date"].max() - df["date"].min()).days,
        }

    def skill_sample_data(self, filename: str, n: int = 10) -> dict[str, Any]:
        """Return a random sample for quick inspection."""
        df = self.cache.get(filename) or pd.read_csv(DATA_DIR / filename)
        return {"sample": df.sample(min(n, len(df))).to_dict(orient="records")}

    # ── ADK run interface ────────────────────────────────────────────────────

    def run(self, task: dict[str, Any]) -> dict[str, Any]:
        """
        task = {
            "action": "discover" | "load" | "date_range" | "sample",
            "filename": str (optional),
        }
        """
        action = task.get("action", "discover")
        filename = task.get("filename", "")

        if action == "discover":
            return self.skill_discover_datasets()
        elif action == "load":
            return self.skill_load_dataset(filename)
        elif action == "date_range":
            return self.skill_get_date_range(filename)
        elif action == "sample":
            return self.skill_sample_data(filename, task.get("n", 10))
        else:
            return {"error": f"Unknown action: {action}"}


# Standalone test
if __name__ == "__main__":
    agent = DataIngestorAgent()
    print(agent.run({"action": "discover"}))
    print(agent.run({"action": "load", "filename": "sales_data.csv"}))
