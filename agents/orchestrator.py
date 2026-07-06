"""
InsightFlow — Orchestrator Agent (ADK Root Agent)
Routes user queries to specialist agents, runs tasks in parallel where possible,
and assembles the final unified response.
"""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any
from datetime import datetime

from agents.ingestor_agent import DataIngestorAgent
from agents.analyst_agent import AnalystAgent
from agents.anomaly_agent import AnomalyDetectorAgent
from agents.report_agent import ReportWriterAgent


class InsightFlowOrchestrator:
    """
    ADK-style root agent for InsightFlow.
    Demonstrates: multi-agent coordination, parallel execution,
    MCP tool usage, agent skills, and secure data handling.
    """

    def __init__(self):
        self.name = "InsightFlowOrchestrator"
        self.version = "1.0.0"
        self.ingestor  = DataIngestorAgent()
        self.analyst   = AnalystAgent()
        self.anomaly   = AnomalyDetectorAgent()
        self.reporter  = ReportWriterAgent()
        self._conversation_history: list[dict] = []
        self._session_context: dict[str, Any] = {}

    # ── Intent classifier ────────────────────────────────────────────────────

    def _classify_intent(self, query: str) -> str:
        """Simple keyword-based intent classifier."""
        q = query.lower()
        if any(k in q for k in ["anomal", "unusual", "spike", "drop", "alert", "weird", "strange"]):
            return "anomaly"
        if any(k in q for k in ["forecast", "predict", "future", "next", "trend"]):
            return "forecast"
        if any(k in q for k in ["why", "explain", "reason", "cause", "driver", "factor"]):
            return "explain"
        if any(k in q for k in ["report", "summary", "overview", "digest", "brief"]):
            return "report"
        if any(k in q for k in ["top", "best", "worst", "rank", "highest", "lowest"]):
            return "ranking"
        if any(k in q for k in ["compare", "vs", "versus", "difference", "between"]):
            return "comparison"
        if any(k in q for k in ["churn", "customer", "retention", "segment"]):
            return "customer"
        if any(k in q for k in ["stock", "inventory", "reorder", "supply"]):
            return "inventory"
        if any(k in q for k in ["marketing", "channel", "roas", "ads", "spend"]):
            return "marketing"
        return "general"

    # ── Orchestration plans ──────────────────────────────────────────────────

    def _plan_anomaly_analysis(self) -> list[dict]:
        return [
            {"agent": "anomaly", "action": "revenue",    "key": "revenue_anomalies"},
            {"agent": "anomaly", "action": "inventory",  "key": "inventory_alerts"},
            {"agent": "anomaly", "action": "marketing",  "key": "marketing_anomalies"},
            {"agent": "anomaly", "action": "churn",      "key": "churn_risk"},
        ]

    def _plan_general_analysis(self) -> list[dict]:
        return [
            {"agent": "analyst", "action": "revenue_trend",    "key": "revenue_trend"},
            {"agent": "analyst", "action": "top_performers",   "key": "top_categories"},
            {"agent": "analyst", "action": "segment_breakdown","key": "segments"},
            {"agent": "anomaly", "action": "revenue",          "key": "anomalies"},
        ]

    def _plan_full_report(self) -> list[dict]:
        return [
            {"agent": "analyst", "action": "revenue_trend",       "key": "revenue_trend"},
            {"agent": "analyst", "action": "feature_importance",  "key": "feature_importance"},
            {"agent": "analyst", "action": "segment_breakdown",   "key": "segments"},
            {"agent": "analyst", "action": "channel_performance", "key": "channel_perf"},
            {"agent": "anomaly", "action": "revenue",             "key": "revenue_anomalies"},
            {"agent": "anomaly", "action": "churn",               "key": "churn_risk"},
        ]

    # ── Parallel execution ───────────────────────────────────────────────────

    def _execute_plan(self, plan: list[dict]) -> dict[str, Any]:
        """Execute agent tasks in parallel using ThreadPoolExecutor."""
        results = {}
        agent_map = {
            "ingestor": self.ingestor,
            "analyst": self.analyst,
            "anomaly": self.anomaly,
            "reporter": self.reporter,
        }

        def run_task(task: dict) -> tuple[str, Any]:
            agent = agent_map.get(task["agent"])
            if not agent:
                return task["key"], {"error": f"Unknown agent: {task['agent']}"}
            start = time.time()
            result = agent.run({k: v for k, v in task.items() if k not in ("agent", "key")})
            result["_execution_ms"] = round((time.time() - start) * 1000)
            return task["key"], result

        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(run_task, t): t for t in plan}
            for future in as_completed(futures):
                key, result = future.result()
                results[key] = result

        return results

    # ── Main entry point ─────────────────────────────────────────────────────

    def run(self, query: str, include_report: bool = True) -> dict[str, Any]:
        """
        Main ADK run interface.
        1. Classify intent
        2. Select execution plan
        3. Run agents in parallel
        4. Generate NL report
        5. Return unified response
        """
        start_total = time.time()
        intent = self._classify_intent(query)

        # Select plan
        plan_map = {
            "anomaly": self._plan_anomaly_analysis,
            "report": self._plan_full_report,
            "explain": self._plan_full_report,
        }
        plan_fn = plan_map.get(intent, self._plan_general_analysis)
        plan = plan_fn()

        # Execute agents in parallel
        agent_results = self._execute_plan(plan)

        # Generate report
        report_result = {}
        if include_report:
            report_result = self.reporter.run({
                "action": "report",
                "data": agent_results,
                "report_type": intent,
                "query": query,
            })

        # Build conversation history entry
        entry = {
            "timestamp": datetime.now().isoformat(),
            "query": query,
            "intent": intent,
            "agents_used": [t["agent"] for t in plan],
        }
        self._conversation_history.append(entry)
        self._session_context["last_intent"] = intent
        self._session_context["last_results"] = agent_results

        total_ms = round((time.time() - start_total) * 1000)

        return {
            "status": "ok",
            "query": query,
            "intent": intent,
            "agent_results": agent_results,
            "report": report_result.get("report", ""),
            "report_id": report_result.get("id", ""),
            "agents_run": len(plan),
            "total_execution_ms": total_ms,
            "timestamp": datetime.now().isoformat(),
        }

    def run_full_dashboard(self) -> dict[str, Any]:
        """Run all agents and return data for the live dashboard."""
        plan = self._plan_full_report() + [
            {"agent": "anomaly", "action": "inventory", "key": "inventory_alerts"},
            {"agent": "anomaly", "action": "marketing", "key": "marketing_anomalies"},
        ]
        return self._execute_plan(plan)

    def get_conversation_history(self) -> list[dict]:
        return self._conversation_history

    def get_status(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "version": self.version,
            "agents": ["DataIngestorAgent", "AnalystAgent",
                        "AnomalyDetectorAgent", "ReportWriterAgent"],
            "mcp_servers": ["DB MCP", "Analytics MCP", "Alert MCP"],
            "conversation_turns": len(self._conversation_history),
        }


# ── CLI test ────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    query = " ".join(sys.argv[1:]) or "Give me a full business summary"
    print(f"\n🤖 InsightFlow Orchestrator\n{'─'*50}")
    print(f"Query: {query}\n")

    orch = InsightFlowOrchestrator()
    result = orch.run(query, include_report=bool(os.getenv("ANTHROPIC_API_KEY")))

    print(f"Intent detected: {result['intent']}")
    print(f"Agents run: {result['agents_run']}")
    print(f"Total time: {result['total_execution_ms']}ms\n")

    if result["report"]:
        print("─── REPORT ───────────────────────────────────")
        print(result["report"])
    else:
        print("(Set ANTHROPIC_API_KEY in .env for NL report generation)")
        print("\nRaw results:")
        for k, v in result["agent_results"].items():
            print(f"\n{k}: {json.dumps(v, indent=2, default=str)[:400]}...")
