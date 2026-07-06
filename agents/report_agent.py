"""
InsightFlow — Report Writer Agent
Uses Google Gemini API for natural language report generation.
Falls back to rule-based reports if no API key is set.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import json
from datetime import datetime
from pathlib import Path
from typing import Any
from config import GOOGLE_API_KEY, REPORTS_DIR

AGENT_NAME = "ReportWriterAgent"

SYSTEM_PROMPT = """You are InsightFlow's business intelligence report writer.
Given structured data from multiple analysis agents, write a concise, actionable executive report.

Rules:
- Use clear business language, no jargon
- Lead with the most important insight
- Highlight anomalies prominently
- Include specific numbers and percentages
- End with 3 concrete action recommendations
- Format with Markdown headers (##) and bullet points
- Keep total length under 600 words
"""


def _call_gemini(prompt: str, max_tokens: int = 1000) -> str:
    import urllib.request
    import json as _json
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-1.5-flash:generateContent?key={GOOGLE_API_KEY}"
    )
    body = {
        "contents": [{"parts": [{"text": SYSTEM_PROMPT + "\n\n" + prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.4},
    }
    data = _json.dumps(body).encode()
    req = urllib.request.Request(url, data=data,
                                  headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = _json.loads(r.read())
    return resp["candidates"][0]["content"]["parts"][0]["text"]


class ReportWriterAgent:
    def __init__(self):
        self.name = AGENT_NAME
        self._has_api = bool(GOOGLE_API_KEY and GOOGLE_API_KEY != "your_google_api_key_here")

    def skill_generate_report(self, analysis_results: dict[str, Any],
                               report_type: str = "daily_summary",
                               query: str = "") -> dict[str, Any]:
        if not self._has_api:
            return self._fallback_report(analysis_results, report_type)
        prompt = f"""
Report type: {report_type}
User question: {query or 'Generate a comprehensive business summary.'}
Analysis data:
{json.dumps(analysis_results, indent=2, default=str)[:6000]}
Write the executive report now.
"""
        try:
            report_text = _call_gemini(prompt, max_tokens=1000)
        except Exception as e:
            print(f"Gemini API error: {e} — using fallback")
            return self._fallback_report(analysis_results, report_type)
        report = {
            "id": f"RPT-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
            "generated_at": datetime.now().isoformat(),
            "report_type": report_type,
            "query": query,
            "report": report_text,
            "sources": list(analysis_results.keys()),
            "model": "gemini-1.5-flash",
        }
        self._save_report(report)
        return {"status": "ok", **report}

    def skill_generate_anomaly_digest(self, anomalies: dict[str, Any]) -> dict[str, Any]:
        if not self._has_api:
            return {"report": "Anomaly digest unavailable (no API key)."}
        prompt = f"Summarise these anomalies in 3-4 bullet points:\n{json.dumps(anomalies, indent=2, default=str)[:3000]}"
        try:
            return {"status": "ok", "digest": _call_gemini(prompt, max_tokens=400)}
        except Exception as e:
            return {"error": str(e)}

    def skill_answer_question(self, question: str, context: dict[str, Any]) -> dict[str, Any]:
        if not self._has_api:
            return {"answer": "API key required for Q&A."}
        prompt = f"Question: {question}\nData:\n{json.dumps(context, indent=2, default=str)[:5000]}\nAnswer in under 200 words with specific numbers."
        try:
            return {"status": "ok", "answer": _call_gemini(prompt, max_tokens=500), "question": question}
        except Exception as e:
            return {"error": str(e)}

    def _fallback_report(self, data: dict[str, Any], report_type: str) -> dict[str, Any]:
        lines = [f"## InsightFlow Report — {report_type.replace('_', ' ').title()}",
                 f"*Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}*", ""]
        for section, result in data.items():
            lines.append(f"### {section.replace('_', ' ').title()}")
            if isinstance(result, dict):
                for k, v in list(result.items())[:6]:
                    if not k.startswith("_"):
                        lines.append(f"- **{k}**: {v}")
            lines.append("")
        report_text = "\n".join(lines)
        report = {"id": f"RPT-{datetime.now().strftime('%Y%m%d-%H%M%S')}",
                  "generated_at": datetime.now().isoformat(),
                  "report_type": report_type, "report": report_text,
                  "sources": list(data.keys()), "model": "fallback"}
        self._save_report(report)
        return {"status": "ok", **report}

    def _save_report(self, report: dict) -> None:
        REPORTS_DIR.mkdir(exist_ok=True)
        (REPORTS_DIR / f"{report['id']}.json").write_text(json.dumps(report, indent=2, default=str))
        (REPORTS_DIR / f"{report['id']}.md").write_text(report.get("report", ""))

    def skill_list_reports(self, limit: int = 10) -> dict[str, Any]:
        files = sorted(REPORTS_DIR.glob("RPT-*.json"), reverse=True)[:limit]
        reports = []
        for f in files:
            try:
                r = json.loads(f.read_text())
                reports.append({"id": r["id"], "generated_at": r["generated_at"],
                                 "type": r.get("report_type"), "query": r.get("query", "")})
            except Exception:
                pass
        return {"count": len(reports), "reports": reports}

    def run(self, task: dict[str, Any]) -> dict[str, Any]:
        action = task.get("action", "report")
        if action == "report":
            return self.skill_generate_report(task.get("data", {}), task.get("report_type", "daily_summary"), task.get("query", ""))
        elif action == "anomaly_digest":
            return self.skill_generate_anomaly_digest(task.get("anomalies", {}))
        elif action == "qa":
            return self.skill_answer_question(task.get("question", ""), task.get("context", {}))
        elif action == "list":
            return self.skill_list_reports()
        return {"error": f"Unknown action: {action}"}
