# ⚡ InsightFlow — Autonomous Multi-Agent Business Intelligence

> Kaggle Capstone: 5-Day AI Agents with Google | **Track: Agents for Business**

InsightFlow is a production-ready multi-agent BI system that autonomously ingests business data,
detects anomalies, explains revenue drivers with LightGBM + SHAP, and generates executive
reports using Claude — all coordinated by an ADK-style orchestrator agent.

---

## 🏗️ Architecture

```
User Query
    │
    ▼
┌─────────────────────────────────────────┐
│         ORCHESTRATOR AGENT (ADK)        │
│  Classify intent → Plan → Parallel run │
└──────┬──────────┬──────────┬────────────┘
       │          │          │
  ┌────▼───┐ ┌───▼────┐ ┌──▼──────┐ ┌──────────┐
  │Ingestor│ │Analyst │ │Anomaly  │ │ Report   │
  │ Agent  │ │ Agent  │ │Detector │ │ Writer   │
  │        │ │LGBM+   │ │Isolation│ │ Claude   │
  │4 skills│ │SHAP    │ │Forest   │ │ API NLG  │
  └────┬───┘ └───┬────┘ └──┬──────┘ └──┬───────┘
       │         │          │            │
  ┌────▼─────────▼──────────▼────────────▼──────┐
  │              MCP SERVER LAYER               │
  │   DB MCP  │  Analytics MCP  │  Alert MCP   │
  └─────────────────────────────────────────────┘
```

## ✨ Features

- **4 specialist agents** — Data Ingestor, Analyst, Anomaly Detector, Report Writer
- **3 custom MCP servers** — DB, Analytics, Alerts
- **18 agent skills** across all agents
- **Parallel execution** — agents run concurrently (ThreadPoolExecutor)
- **LightGBM + SHAP** — explainable revenue driver analysis
- **Isolation Forest** — unsupervised anomaly detection
- **Claude API** — natural language executive report generation
- **Live dashboard** — React + Recharts UI with dark theme
- **Real-time alerts** — in-app, with optional Slack integration
- **No dataset download required** — generates realistic synthetic data automatically

## 🚀 Quick Start

```bash
# 1. Clone and install
git clone https://github.com/ashok910/insightflow
cd insightflow
pip install -r requirements.txt

# 2. Configure (copy and edit .env)
cp .env.example .env
# Add your ANTHROPIC_API_KEY (get free at console.anthropic.com)

# 3. Generate sample datasets
python scripts/generate_data.py

# 4. Start the API server
python main.py

# 5. Open dashboard
open dashboard/index.html
# or just double-click dashboard/index.html in your file explorer
```

**Dashboard:** `http://localhost:8000`
**API Docs:** `http://localhost:8000/docs`

## 📁 Project Structure

```
insightflow/
├── agents/
│   ├── orchestrator.py      # ADK root agent — routes & coordinates
│   ├── ingestor_agent.py    # Data loading & validation
│   ├── analyst_agent.py     # LightGBM + SHAP analysis
│   ├── anomaly_agent.py     # Isolation Forest detection
│   └── report_agent.py      # Claude API NLG reports
├── mcp_servers/
│   ├── db_server.py         # CSV/SQL data access tools
│   ├── analytics_server.py  # Pandas stats & trend tools
│   └── alert_server.py      # Slack/email/in-app alerts
├── dashboard/
│   └── index.html           # React dashboard (single file)
├── scripts/
│   └── generate_data.py     # Synthetic data generator
├── data/                    # Generated datasets (auto-created)
├── reports/                 # Saved AI reports (auto-created)
├── main.py                  # FastAPI backend
├── config.py                # App configuration
├── requirements.txt
└── .env.example
```

## 📊 Datasets (auto-generated — no download needed)

| Dataset | Rows | Description |
|---|---|---|
| `sales_data.csv` | ~3,600 | Daily revenue by category/channel/region (1 year) |
| `marketing_data.csv` | ~1,825 | Daily ad spend, impressions, ROAS by channel |
| `inventory_data.csv` | ~520 | Weekly stock levels for 10 products |
| `customer_data.csv` | 2,000 | Customer segments, CLV, churn probability |

> **Real data option:** Swap any CSV with your own. Same column names = plug-and-play.
> For public datasets, see: [Kaggle Retail Dataset](https://www.kaggle.com/datasets/aniruddhachoudhury/amazon-sales-report)

## 🛡️ Security

- All API keys via environment variables (never hardcoded)
- Input validation in every MCP tool
- `.env` excluded from git via `.gitignore`
- No `eval()` or `exec()` usage

## 📋 ADK Concepts Demonstrated

| Concept | Where |
|---|---|
| Multi-agent system | `orchestrator.py` → 4 sub-agents |
| MCP servers | `mcp_servers/` — DB, Analytics, Alerts |
| Agent skills | 18 `skill_*` methods across agents |
| Parallel agent execution | `ThreadPoolExecutor` in orchestrator |
| Security features | Env vars, input validation |
| NLG with Claude API | `report_agent.py` |

## 🏆 License

CC-BY 4.0 — as required by the Kaggle competition rules.
