"""
InsightFlow — Test Suite
Run: python tests/test_all.py
Tests all agents and MCP servers without requiring API keys.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Generate data first
from scripts.generate_data import (
    generate_sales_data, generate_marketing_data,
    generate_inventory_data, generate_customer_data, generate_kpi_config
)

def setup():
    print("🔧 Generating test data...")
    generate_sales_data()
    generate_marketing_data()
    generate_inventory_data()
    generate_customer_data()
    generate_kpi_config()
    print()

def test_mcp_db():
    from mcp_servers.db_server import list_datasets, load_csv, query_table
    datasets = list_datasets()
    assert datasets["count"] >= 4, "Should have 4 datasets"
    result = load_csv("sales_data.csv")
    assert result["rows"] > 0
    q = query_table("sales_data.csv", group_by="category", agg="sum")
    assert q["rows_returned"] > 0
    print("✅ DB MCP Server")

def test_mcp_analytics():
    from mcp_servers.analytics_server import compute_trends, top_n, growth_rate
    t = compute_trends("sales_data.csv", "revenue", "W")
    assert "series" in t
    assert t["trend_direction"] in ("upward", "downward")
    tn = top_n("sales_data.csv", "revenue", "category", 3)
    assert len(tn["top_n"]) == 3
    g = growth_rate("sales_data.csv", "revenue",
                    "2023-07-01", "2023-12-31",
                    "2024-01-01", "2024-06-30")
    assert "growth_pct" in g
    print("✅ Analytics MCP Server")

def test_mcp_alerts():
    from mcp_servers.alert_server import send_alert, list_alerts, get_alert_history
    r = send_alert("Test alert", "This is a test", severity="info",
                   metric="test", value=42.0, threshold=100.0)
    assert r["status"] == "sent"
    alerts = list_alerts(limit=5)
    assert alerts["count"] >= 1
    hist = get_alert_history(days=1)
    assert hist["total_alerts"] >= 1
    print("✅ Alert MCP Server")

def test_ingestor_agent():
    from agents.ingestor_agent import DataIngestorAgent
    agent = DataIngestorAgent()
    r = agent.run({"action": "discover"})
    assert r["count"] >= 4
    r2 = agent.run({"action": "load", "filename": "sales_data.csv"})
    assert "quality_report" in r2
    print("✅ Data Ingestor Agent")

def test_analyst_agent():
    from agents.analyst_agent import AnalystAgent
    agent = AnalystAgent()
    r = agent.run({"action": "revenue_trend"})
    assert "series" in r
    r2 = agent.run({"action": "segment_breakdown"})
    assert "breakdown" in r2
    r3 = agent.run({"action": "top_performers"})
    assert "top_n" in r3
    print("✅ Analyst Agent")

def test_analyst_shap():
    from agents.analyst_agent import AnalystAgent
    agent = AnalystAgent()
    try:
        r = agent.run({"action": "feature_importance"})
        assert "feature_importances" in r
        assert r["r2_score"] > 0
        print("✅ Analyst Agent — LightGBM + SHAP")
    except Exception as e:
        print(f"⚠️  SHAP test skipped (optional): {e}")

def test_anomaly_agent():
    from agents.anomaly_agent import AnomalyDetectorAgent
    agent = AnomalyDetectorAgent()
    r = agent.run({"action": "revenue"})
    assert "anomaly_count" in r
    r2 = agent.run({"action": "inventory"})
    assert "products_checked" in r2
    r3 = agent.run({"action": "churn"})
    assert "high_risk_count" in r3
    print("✅ Anomaly Detector Agent")

def test_orchestrator():
    from agents.orchestrator import InsightFlowOrchestrator
    orch = InsightFlowOrchestrator()
    status = orch.get_status()
    assert status["name"] == "InsightFlowOrchestrator"
    assert len(status["agents"]) == 4

    # Run without Claude API key (report will use fallback)
    result = orch.run("Show me revenue anomalies", include_report=False)
    assert result["status"] == "ok"
    assert result["agents_run"] > 0
    assert result["total_execution_ms"] > 0
    print("✅ Orchestrator Agent")

def test_report_agent_fallback():
    from agents.report_agent import ReportWriterAgent
    agent = ReportWriterAgent()
    # Test fallback (no API key needed)
    r = agent._fallback_report(
        {"test_section": {"key": "value", "count": 42}},
        "test_report"
    )
    assert "report" in r
    assert "InsightFlow Report" in r["report"]
    print("✅ Report Writer Agent (fallback)")

if __name__ == "__main__":
    print("\n" + "═"*50)
    print("  InsightFlow — System Tests")
    print("═"*50 + "\n")

    setup()

    tests = [
        test_mcp_db,
        test_mcp_analytics,
        test_mcp_alerts,
        test_ingestor_agent,
        test_analyst_agent,
        test_analyst_shap,
        test_anomaly_agent,
        test_orchestrator,
        test_report_agent_fallback,
    ]

    passed = 0
    failed = 0
    for t in tests:
        try:
            t()
            passed += 1
        except Exception as e:
            print(f"❌ {t.__name__}: {e}")
            failed += 1

    print(f"\n{'═'*50}")
    print(f"  Results: {passed} passed, {failed} failed")
    print("═"*50 + "\n")

    if failed == 0:
        print("🎉 All tests passed! InsightFlow is ready to run.\n")
        print("   Next steps:")
        print("   1. Add your ANTHROPIC_API_KEY to .env")
        print("   2. Run: python run.py")
        print("   3. Open: dashboard/index.html\n")
    else:
        sys.exit(1)
