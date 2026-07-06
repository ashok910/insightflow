"""
InsightFlow — Analyst Agent
Skills: LightGBM trend forecasting, SHAP feature importance, segment analysis.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
import numpy as np
from pathlib import Path
from typing import Any
from config import DATA_DIR
from mcp_servers.analytics_server import compute_trends, top_n, growth_rate, correlation


AGENT_NAME = "AnalystAgent"


class AnalystAgent:
    def __init__(self):
        self.name = AGENT_NAME
        self._models: dict = {}

    # ── Skills ───────────────────────────────────────────────────────────────

    def skill_revenue_trend(self, filename: str = "sales_data.csv",
                            freq: str = "W") -> dict[str, Any]:
        """Weekly/monthly revenue trend with growth rate."""
        trend = compute_trends(filename, "revenue", freq)
        yoy = growth_rate(
            filename, "revenue",
            "2023-07-01", "2023-12-31",
            "2024-01-01", "2024-06-30",
        )
        return {**trend, "half_year_comparison": yoy}

    def skill_top_performers(self, filename: str = "sales_data.csv",
                              group_by: str = "category", n: int = 5) -> dict[str, Any]:
        """Top performing segments by revenue."""
        return top_n(filename, "revenue", group_by, n)

    def skill_feature_importance(self, filename: str = "sales_data.csv") -> dict[str, Any]:
        """
        Train LightGBM to predict revenue, return SHAP feature importances.
        Uses category, channel, region, units_sold as features.
        """
        try:
            import lightgbm as lgb
            import shap
        except ImportError:
            return {"error": "lightgbm or shap not installed. Run: pip install lightgbm shap"}

        df = pd.read_csv(DATA_DIR / filename)
        required = {"revenue", "units_sold"}
        if not required.issubset(df.columns):
            return {"error": f"Need columns: {required}"}

        # Encode categoricals
        cat_cols = [c for c in ["category", "channel", "region"] if c in df.columns]
        for c in cat_cols:
            df[c] = df[c].astype("category").cat.codes

        feature_cols = cat_cols + [c for c in ["units_sold", "returns"] if c in df.columns]
        X = df[feature_cols].fillna(0)
        y = df["revenue"]

        model = lgb.LGBMRegressor(n_estimators=100, random_state=42, verbose=-1)
        model.fit(X, y)

        explainer = shap.TreeExplainer(model)
        shap_values = explainer.shap_values(X[:500])  # sample for speed
        mean_abs_shap = np.abs(shap_values).mean(axis=0)

        importances = sorted(
            [{"feature": f, "importance": round(float(v), 4)}
             for f, v in zip(feature_cols, mean_abs_shap)],
            key=lambda x: x["importance"], reverse=True
        )
        self._models[filename] = model

        r2 = model.score(X, y)
        return {
            "status": "ok",
            "model": "LightGBM",
            "r2_score": round(r2, 4),
            "feature_importances": importances,
            "top_driver": importances[0]["feature"] if importances else "unknown",
        }

    def skill_segment_breakdown(self, filename: str = "sales_data.csv",
                                 segment_col: str = "category") -> dict[str, Any]:
        """Revenue share and growth by segment."""
        df = pd.read_csv(DATA_DIR / filename)
        if "revenue" not in df.columns or segment_col not in df.columns:
            return {"error": "Missing required columns."}

        total = df["revenue"].sum()
        breakdown = []
        for seg, grp in df.groupby(segment_col):
            seg_total = grp["revenue"].sum()
            breakdown.append({
                "segment": str(seg),
                "total_revenue": round(float(seg_total), 2),
                "share_pct": round(float(seg_total / total * 100), 2),
            })
        breakdown.sort(key=lambda x: x["total_revenue"], reverse=True)
        return {"status": "ok", "breakdown": breakdown}

    def skill_channel_performance(self) -> dict[str, Any]:
        """Compare marketing channel ROAS and spend efficiency."""
        return top_n("marketing_data.csv", "roas", "channel", n=5)

    # ── ADK run ──────────────────────────────────────────────────────────────

    def run(self, task: dict[str, Any]) -> dict[str, Any]:
        action = task.get("action", "revenue_trend")
        params = {k: v for k, v in task.items() if k != "action"}

        dispatch = {
            "revenue_trend": self.skill_revenue_trend,
            "top_performers": self.skill_top_performers,
            "feature_importance": self.skill_feature_importance,
            "segment_breakdown": self.skill_segment_breakdown,
            "channel_performance": self.skill_channel_performance,
        }
        fn = dispatch.get(action)
        if fn is None:
            return {"error": f"Unknown action: {action}"}
        try:
            return fn(**params) if params else fn()
        except Exception as e:
            return {"error": str(e)}


if __name__ == "__main__":
    a = AnalystAgent()
    print(a.run({"action": "revenue_trend"}))
    print(a.run({"action": "feature_importance"}))
