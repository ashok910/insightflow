"""
InsightFlow — Anomaly Detector Agent
Uses Isolation Forest to detect revenue/inventory/marketing anomalies.
Fires alerts via the Alert MCP server.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pandas as pd
import numpy as np
from typing import Any
from config import DATA_DIR, ANOMALY_CONTAMINATION
from mcp_servers.alert_server import send_alert


AGENT_NAME = "AnomalyDetectorAgent"


class AnomalyDetectorAgent:
    def __init__(self):
        self.name = AGENT_NAME

    def _run_isolation_forest(self, values: np.ndarray,
                               contamination: float = ANOMALY_CONTAMINATION) -> np.ndarray:
        """Returns array of -1 (anomaly) or 1 (normal)."""
        try:
            from sklearn.ensemble import IsolationForest
        except ImportError:
            return np.ones(len(values))
        model = IsolationForest(contamination=contamination, random_state=42)
        return model.fit_predict(values.reshape(-1, 1))

    # ── Skills ───────────────────────────────────────────────────────────────

    def skill_detect_revenue_anomalies(self,
                                        filename: str = "sales_data.csv") -> dict[str, Any]:
        """Detect days with anomalous revenue using Isolation Forest."""
        df = pd.read_csv(DATA_DIR / filename, parse_dates=["date"])
        daily = df.groupby("date")["revenue"].sum().reset_index()
        daily = daily.sort_values("date")

        preds = self._run_isolation_forest(daily["revenue"].values)
        anomaly_rows = daily[preds == -1].copy()
        anomaly_rows["z_score"] = (
            (anomaly_rows["revenue"] - daily["revenue"].mean())
            / daily["revenue"].std()
        ).round(2)

        anomalies = anomaly_rows.to_dict(orient="records")
        for a in anomalies:
            a["date"] = str(a["date"].date()) if hasattr(a["date"], "date") else str(a["date"])

        # Fire alerts for critical anomalies
        critical = [a for a in anomalies if abs(a.get("z_score", 0)) > 3]
        for c in critical[:3]:  # cap at 3 alerts
            send_alert(
                title=f"Revenue anomaly on {c['date']}",
                message=f"Revenue was ${c['revenue']:,.0f} (z={c['z_score']}). "
                        f"Mean daily revenue: ${daily['revenue'].mean():,.0f}",
                severity="critical" if abs(c["z_score"]) > 4 else "warning",
                metric="revenue",
                value=c["revenue"],
                threshold=daily["revenue"].mean(),
            )

        return {
            "status": "ok",
            "total_days": len(daily),
            "anomaly_count": len(anomalies),
            "critical_anomalies": len(critical),
            "mean_daily_revenue": round(float(daily["revenue"].mean()), 2),
            "std_daily_revenue": round(float(daily["revenue"].std()), 2),
            "anomalies": anomalies[:20],
        }

    def skill_detect_inventory_alerts(self,
                                       filename: str = "inventory_data.csv") -> dict[str, Any]:
        """Flag products at risk of stockout or over-stock."""
        df = pd.read_csv(DATA_DIR / filename, parse_dates=["date"])
        latest = df.sort_values("date").groupby("product_id").last().reset_index()

        at_risk = latest[latest["stock_level"] <= latest["reorder_point"]].copy()
        overstocked = latest[latest["stock_level"] > 500].copy()

        for _, row in at_risk.iterrows():
            send_alert(
                title=f"Low stock: {row['product_name']}",
                message=f"Stock level {row['stock_level']} units ≤ reorder point {row['reorder_point']}.",
                severity="warning",
                metric="stock_level",
                value=float(row["stock_level"]),
                threshold=float(row["reorder_point"]),
            )

        return {
            "status": "ok",
            "products_checked": len(latest),
            "at_risk_count": len(at_risk),
            "overstocked_count": len(overstocked),
            "at_risk_products": at_risk[["product_name", "stock_level", "reorder_point"]].to_dict(orient="records"),
            "overstocked_products": overstocked[["product_name", "stock_level"]].to_dict(orient="records"),
        }

    def skill_detect_marketing_anomalies(self,
                                          filename: str = "marketing_data.csv") -> dict[str, Any]:
        """Detect channels with anomalous ROAS or CTR drops."""
        df = pd.read_csv(DATA_DIR / filename, parse_dates=["date"])
        issues = []

        for ch, grp in df.groupby("channel"):
            preds = self._run_isolation_forest(grp["roas"].values)
            bad_rows = grp[preds == -1]
            if len(bad_rows) > 0:
                worst = bad_rows.loc[bad_rows["roas"].idxmin()]
                issues.append({
                    "channel": ch,
                    "anomaly_days": int(len(bad_rows)),
                    "worst_roas": round(float(worst["roas"]), 3),
                    "worst_date": str(worst["date"].date()),
                    "mean_roas": round(float(grp["roas"].mean()), 3),
                })
                if worst["roas"] < 1.0:
                    send_alert(
                        title=f"ROAS below break-even: {ch}",
                        message=f"ROAS dropped to {worst['roas']:.2f} on {worst['date'].date()}. "
                                f"Spending more than earning!",
                        severity="critical",
                        metric="roas",
                        value=float(worst["roas"]),
                        threshold=1.0,
                    )

        return {"status": "ok", "channels_analysed": df["channel"].nunique(),
                "issues_found": len(issues), "issues": issues}

    def skill_customer_churn_risk(self,
                                   filename: str = "customer_data.csv") -> dict[str, Any]:
        """Identify high churn-risk customers."""
        df = pd.read_csv(DATA_DIR / filename)
        if "churn_probability" not in df.columns:
            return {"error": "No churn_probability column."}

        high_risk = df[df["churn_probability"] > 0.75].sort_values(
            "churn_probability", ascending=False)
        count = len(high_risk)

        if count > 0:
            send_alert(
                title=f"{count} high churn-risk customers detected",
                message=f"Average churn probability: {high_risk['churn_probability'].mean():.1%}. "
                        f"Top segment at risk: {high_risk['segment'].mode()[0]}.",
                severity="warning",
                metric="churn_probability",
                value=float(high_risk["churn_probability"].mean()),
                threshold=0.75,
            )

        return {
            "status": "ok",
            "total_customers": len(df),
            "high_risk_count": count,
            "high_risk_pct": round(count / len(df) * 100, 2),
            "top_at_risk": high_risk[["customer_id", "segment", "churn_probability", "clv"]]
                           .head(10).to_dict(orient="records"),
        }

    # ── ADK run ──────────────────────────────────────────────────────────────

    def run(self, task: dict[str, Any]) -> dict[str, Any]:
        action = task.get("action", "revenue")
        dispatch = {
            "revenue": self.skill_detect_revenue_anomalies,
            "inventory": self.skill_detect_inventory_alerts,
            "marketing": self.skill_detect_marketing_anomalies,
            "churn": self.skill_customer_churn_risk,
        }
        fn = dispatch.get(action)
        return fn() if fn else {"error": f"Unknown action: {action}"}


if __name__ == "__main__":
    a = AnomalyDetectorAgent()
    print(a.run({"action": "revenue"}))
