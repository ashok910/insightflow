"""
InsightFlow Sample Data Generator
Generates realistic business datasets so the app works immediately without downloading anything.
"""
import pandas as pd
import numpy as np
from pathlib import Path
import json
from datetime import datetime, timedelta
import random

random.seed(42)
np.random.seed(42)

DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(exist_ok=True)


def generate_sales_data():
    """12 months of daily sales across 5 product categories."""
    dates = pd.date_range("2023-07-01", "2024-06-30", freq="D")
    categories = ["Electronics", "Apparel", "Home & Garden", "Sports", "Beauty"]
    records = []

    for date in dates:
        dow = date.dayofweek
        month = date.month
        # Seasonal multiplier
        seasonal = 1.0 + 0.3 * np.sin((month - 3) * np.pi / 6)
        # Weekend boost
        weekend = 1.25 if dow >= 5 else 1.0

        for cat in categories:
            base = {"Electronics": 18000, "Apparel": 9000, "Home & Garden": 7000,
                    "Sports": 6000, "Beauty": 5000}[cat]
            revenue = base * seasonal * weekend * np.random.lognormal(0, 0.12)
            units = int(revenue / np.random.uniform(40, 120))

            # Inject 8 anomalies
            if date == pd.Timestamp("2024-01-15") and cat == "Electronics":
                revenue *= 3.2   # flash sale
            if date == pd.Timestamp("2023-11-24"):
                revenue *= 2.1   # Black Friday
            if date == pd.Timestamp("2024-03-10") and cat == "Apparel":
                revenue *= 0.15  # supply disruption

            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "category": cat,
                "revenue": round(revenue, 2),
                "units_sold": units,
                "returns": int(units * np.random.uniform(0.01, 0.08)),
                "region": random.choice(["North", "South", "East", "West"]),
                "channel": random.choice(["Online", "In-Store", "Mobile"]),
            })

    df = pd.DataFrame(records)
    df.to_csv(DATA_DIR / "sales_data.csv", index=False)
    print(f"✅ sales_data.csv  — {len(df):,} rows")
    return df


def generate_marketing_data():
    """Daily marketing spend and performance metrics."""
    dates = pd.date_range("2023-07-01", "2024-06-30", freq="D")
    channels = ["Google Ads", "Meta Ads", "Email", "SEO", "Influencer"]
    records = []

    for date in dates:
        for ch in channels:
            spend = {"Google Ads": 1200, "Meta Ads": 900, "Email": 150,
                     "SEO": 300, "Influencer": 600}[ch]
            spend *= np.random.lognormal(0, 0.2)
            impressions = int(spend * np.random.uniform(80, 200))
            clicks = int(impressions * np.random.uniform(0.01, 0.05))
            conversions = int(clicks * np.random.uniform(0.02, 0.12))
            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "channel": ch,
                "spend": round(spend, 2),
                "impressions": impressions,
                "clicks": clicks,
                "conversions": conversions,
                "ctr": round(clicks / impressions * 100, 3) if impressions else 0,
                "roas": round((conversions * 85) / spend, 2) if spend else 0,
            })

    df = pd.DataFrame(records)
    df.to_csv(DATA_DIR / "marketing_data.csv", index=False)
    print(f"✅ marketing_data.csv — {len(df):,} rows")
    return df


def generate_inventory_data():
    """Product inventory levels and stockout events."""
    products = [
        ("P001", "iPhone 15 Pro", "Electronics", 999),
        ("P002", "Nike Air Max", "Sports", 149),
        ("P003", "Dyson V15", "Home & Garden", 649),
        ("P004", "Levi's 501", "Apparel", 89),
        ("P005", "SK-II Serum", "Beauty", 199),
        ("P006", "MacBook Air", "Electronics", 1299),
        ("P007", "Yoga Mat Pro", "Sports", 79),
        ("P008", "KitchenAid Mixer", "Home & Garden", 449),
        ("P009", "Zara Dress", "Apparel", 69),
        ("P010", "La Mer Cream", "Beauty", 345),
    ]
    dates = pd.date_range("2023-07-01", "2024-06-30", freq="W")
    records = []

    for pid, name, cat, price in products:
        stock = np.random.randint(200, 800)
        for date in dates:
            sold = int(stock * np.random.uniform(0.05, 0.25))
            restocked = int(np.random.uniform(0, 300)) if stock < 100 else 0
            stock = max(0, stock - sold + restocked)
            records.append({
                "date": date.strftime("%Y-%m-%d"),
                "product_id": pid,
                "product_name": name,
                "category": cat,
                "unit_price": price,
                "stock_level": stock,
                "units_sold": sold,
                "restocked": restocked,
                "stockout": int(stock == 0),
                "reorder_point": 80,
            })

    df = pd.DataFrame(records)
    df.to_csv(DATA_DIR / "inventory_data.csv", index=False)
    print(f"✅ inventory_data.csv — {len(df):,} rows")
    return df


def generate_customer_data():
    """Customer segments and lifetime value metrics."""
    np.random.seed(42)
    n = 2000
    segments = ["Champion", "Loyal", "At-Risk", "New", "Dormant"]
    records = []

    for i in range(n):
        seg = np.random.choice(segments, p=[0.15, 0.25, 0.20, 0.25, 0.15])
        clv_base = {"Champion": 2800, "Loyal": 1400, "At-Risk": 600,
                    "New": 200, "Dormant": 80}[seg]
        records.append({
            "customer_id": f"C{i+1:04d}",
            "segment": seg,
            "clv": round(clv_base * np.random.lognormal(0, 0.4), 2),
            "orders_count": np.random.randint(1, 50),
            "avg_order_value": round(np.random.uniform(30, 400), 2),
            "days_since_last_order": np.random.randint(1, 365),
            "churn_probability": round(np.random.uniform(0, 1), 3),
            "preferred_category": np.random.choice(
                ["Electronics", "Apparel", "Home & Garden", "Sports", "Beauty"]),
            "preferred_channel": np.random.choice(["Online", "In-Store", "Mobile"]),
            "region": np.random.choice(["North", "South", "East", "West"]),
        })

    df = pd.DataFrame(records)
    df.to_csv(DATA_DIR / "customer_data.csv", index=False)
    print(f"✅ customer_data.csv — {len(df):,} rows")
    return df


def generate_kpi_config():
    """KPI thresholds for anomaly detection."""
    config = {
        "kpis": [
            {"name": "Daily Revenue", "metric": "revenue", "threshold_low": 30000,
             "threshold_high": 150000, "unit": "USD"},
            {"name": "Conversion Rate", "metric": "conversions", "threshold_low": 0.01,
             "threshold_high": 0.15, "unit": "ratio"},
            {"name": "Stock Level", "metric": "stock_level", "threshold_low": 80,
             "threshold_high": 10000, "unit": "units"},
            {"name": "ROAS", "metric": "roas", "threshold_low": 1.5,
             "threshold_high": 15.0, "unit": "ratio"},
            {"name": "Churn Risk", "metric": "churn_probability", "threshold_low": 0,
             "threshold_high": 0.75, "unit": "ratio"},
        ],
        "alert_cooldown_minutes": 60,
        "anomaly_sensitivity": 0.1,
    }
    with open(DATA_DIR / "kpi_config.json", "w") as f:
        json.dump(config, f, indent=2)
    print(f"✅ kpi_config.json")


if __name__ == "__main__":
    print("\n🔧 InsightFlow — Generating sample datasets...\n")
    generate_sales_data()
    generate_marketing_data()
    generate_inventory_data()
    generate_customer_data()
    generate_kpi_config()
    print(f"\n✅ All datasets saved to: {DATA_DIR.resolve()}")
    print("   No external downloads needed — you're ready to run InsightFlow!\n")
