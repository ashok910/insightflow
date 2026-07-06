#!/usr/bin/env python3
"""
InsightFlow — One-command launcher
Generates data, then starts the API server.
"""
import subprocess
import sys
import os
from pathlib import Path

BASE = Path(__file__).parent

def run(cmd, **kwargs):
    return subprocess.run(cmd, shell=True, cwd=BASE, **kwargs)

if __name__ == "__main__":
    print("\n" + "═"*52)
    print("  ⚡  InsightFlow — AI Business Intelligence")
    print("═"*52 + "\n")

    # Step 1: Generate data if not present
    if not (BASE / "data" / "sales_data.csv").exists():
        print("📦 Generating sample datasets...")
        run(f"{sys.executable} scripts/generate_data.py", check=True)
    else:
        print("✅ Datasets already present.")

    # Step 2: Create reports dir
    (BASE / "reports").mkdir(exist_ok=True)

    # Step 3: Check API keys
    from dotenv import load_dotenv
    load_dotenv(BASE / ".env")
    key = os.getenv("ANTHROPIC_API_KEY", "")
    google_key = os.getenv("GOOGLE_API_KEY", "")

    if key and key != "your_anthropic_api_key_here":
        print("✅ Anthropic API key found — NL reports enabled.")
    elif google_key and google_key != "your_google_api_key_here":
        print("✅ Google Gemini API key found — NL reports enabled.")
    else:
        print("\n⚠️  No API key found in .env")
        print("   NL report generation will use rule-based fallback.\n")

    print("\n🚀 Starting API server...")
    print("   Dashboard: open dashboard/index.html in your browser")
    print("   API Docs:  http://localhost:8000/docs")
    print("   Press Ctrl+C to stop\n")

    run(f"{sys.executable} main.py")