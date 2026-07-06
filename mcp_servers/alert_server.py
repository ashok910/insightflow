"""
InsightFlow — Alert MCP Server
Tools: send_alert, list_alerts, acknowledge_alert, get_alert_history
Supports: in-app store, Slack (if configured), console fallback
"""
from __future__ import annotations
import json
from datetime import datetime
from pathlib import Path
from typing import Any
from config import SLACK_BOT_TOKEN, SLACK_CHANNEL_ID, REPORTS_DIR

ALERTS_FILE = REPORTS_DIR / "alerts.json"


def _load_alerts() -> list[dict]:
    if ALERTS_FILE.exists():
        try:
            return json.loads(ALERTS_FILE.read_text())
        except Exception:
            return []
    return []


def _save_alerts(alerts: list[dict]) -> None:
    ALERTS_FILE.write_text(json.dumps(alerts, indent=2))


def send_alert(title: str, message: str, severity: str = "warning",
               metric: str = "", value: float = 0.0,
               threshold: float = 0.0) -> dict[str, Any]:
    """
    Send an alert. severity: info | warning | critical
    Saves to local store. If Slack is configured, also posts there.
    """
    alert = {
        "id": f"ALT-{datetime.now().strftime('%Y%m%d%H%M%S%f')[:17]}",
        "timestamp": datetime.now().isoformat(),
        "title": title,
        "message": message,
        "severity": severity,
        "metric": metric,
        "value": value,
        "threshold": threshold,
        "acknowledged": False,
        "channel": "in-app",
    }

    # Console fallback (always)
    icon = {"info": "ℹ️", "warning": "⚠️", "critical": "🚨"}.get(severity, "📢")
    print(f"\n{icon}  ALERT [{severity.upper()}]: {title}")
    print(f"   {message}")

    # Slack (optional)
    if SLACK_BOT_TOKEN and SLACK_CHANNEL_ID:
        try:
            from slack_sdk import WebClient
            client = WebClient(token=SLACK_BOT_TOKEN)
            color = {"info": "#36a64f", "warning": "#ff9800", "critical": "#e53935"}.get(severity, "#607d8b")
            client.chat_postMessage(
                channel=SLACK_CHANNEL_ID,
                attachments=[{
                    "color": color,
                    "title": f"{icon} {title}",
                    "text": message,
                    "footer": f"InsightFlow • {alert['timestamp'][:19]}",
                }],
            )
            alert["channel"] = "slack"
        except Exception as e:
            alert["slack_error"] = str(e)

    alerts = _load_alerts()
    alerts.insert(0, alert)
    _save_alerts(alerts[:200])  # keep last 200

    return {"status": "sent", "alert_id": alert["id"], "channel": alert["channel"]}


def list_alerts(severity: str | None = None, unacknowledged_only: bool = False,
                limit: int = 20) -> dict[str, Any]:
    """List recent alerts with optional filters."""
    alerts = _load_alerts()
    if severity:
        alerts = [a for a in alerts if a["severity"] == severity]
    if unacknowledged_only:
        alerts = [a for a in alerts if not a["acknowledged"]]
    return {"status": "ok", "count": len(alerts[:limit]), "alerts": alerts[:limit]}


def acknowledge_alert(alert_id: str) -> dict[str, Any]:
    """Mark an alert as acknowledged."""
    alerts = _load_alerts()
    for a in alerts:
        if a["id"] == alert_id:
            a["acknowledged"] = True
            a["acknowledged_at"] = datetime.now().isoformat()
            _save_alerts(alerts)
            return {"status": "ok", "alert_id": alert_id, "message": "Alert acknowledged."}
    return {"error": f"Alert {alert_id} not found."}


def get_alert_history(days: int = 7) -> dict[str, Any]:
    """Summary of alerts in the last N days."""
    from datetime import timedelta
    alerts = _load_alerts()
    cutoff = datetime.now() - timedelta(days=days)
    recent = [a for a in alerts
              if datetime.fromisoformat(a["timestamp"]) >= cutoff]
    by_severity = {"info": 0, "warning": 0, "critical": 0}
    for a in recent:
        by_severity[a.get("severity", "info")] = by_severity.get(a.get("severity", "info"), 0) + 1
    return {
        "status": "ok",
        "period_days": days,
        "total_alerts": len(recent),
        "by_severity": by_severity,
        "unacknowledged": sum(1 for a in recent if not a["acknowledged"]),
    }


TOOLS = {
    "send_alert": send_alert,
    "list_alerts": list_alerts,
    "acknowledge_alert": acknowledge_alert,
    "get_alert_history": get_alert_history,
}


def handle_tool_call(tool_name: str, params: dict) -> dict:
    if tool_name not in TOOLS:
        return {"error": f"Unknown tool: {tool_name}"}
    try:
        return TOOLS[tool_name](**params)
    except Exception as e:
        return {"error": str(e)}
