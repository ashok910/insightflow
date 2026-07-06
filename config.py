import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR    = Path(__file__).parent
DATA_DIR    = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
REPORTS_DIR.mkdir(exist_ok=True)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
GOOGLE_API_KEY    = os.getenv("GOOGLE_API_KEY", "")
DATABASE_URL      = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/insightflow.db")
APP_HOST          = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT          = int(os.getenv("APP_PORT", "8000"))
LOG_LEVEL         = os.getenv("LOG_LEVEL", "INFO")
SLACK_BOT_TOKEN   = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_CHANNEL_ID  = os.getenv("SLACK_CHANNEL_ID", "")
ALERT_EMAIL       = os.getenv("ALERT_EMAIL", "")
CLAUDE_MODEL      = "claude-sonnet-4-6"
GEMINI_MODEL      = "gemini-1.5-flash"
ANOMALY_CONTAMINATION = 0.05
FORECAST_HORIZON_DAYS = 30
