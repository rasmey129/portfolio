"""
Daily Price Pipeline.

Runs on a schedule (GitHub Actions cron). Each run:
  1. Ingest    - pull the day's grocery prices (sample generator here; swap in
                 your real Kroger/Target API calls).
  2. Store     - append to a prices table. SQLite by default; set DATABASE_URL
                 to a Postgres connection string to use Supabase/RDS instead.
  3. Detect    - flag prices that moved far from each product's recent history
                 (rolling z-score). This is the anomaly-detection step.
  4. Digest    - an LLM writes a short plain-English summary of what changed.
                 Falls back to a templated summary with no API key.
"""
import os
import sqlite3
import datetime as dt
import random
import pandas as pd

DB_PATH = os.path.join(os.path.dirname(__file__), "prices.db")
Z_THRESHOLD = 2.0
HISTORY_DAYS = 14

BASE_PRICES = {
    "milk_gal": 3.49, "eggs_dozen": 2.79, "peanut_butter_16oz": 2.49,
    "wheat_bread": 1.99, "bananas_lb": 0.59, "cheddar_8oz": 2.99,
    "orange_juice_52oz": 3.29,
}


# ---------- 1. ingest ----------
def ingest_today(day):
    """Return today's prices. Replace this body with real API calls."""
    rows = []
    for product, base in BASE_PRICES.items():
        # normal day: small wiggle. ~8% of the time: a real swing (the anomalies).
        if random.random() < 0.08:
            price = round(base * random.uniform(1.25, 1.6), 2)
        else:
            price = round(base * random.uniform(0.97, 1.03), 2)
        rows.append({"day": day.isoformat(), "product": product, "price": price})
    return pd.DataFrame(rows)


# ---------- 2. store ----------
def get_conn():
    url = os.environ.get("DATABASE_URL")
    if url:  # Postgres path for production
        import psycopg2
        return psycopg2.connect(url), "postgres"
    return sqlite3.connect(DB_PATH), "sqlite"


def init(conn):
    conn.execute("""CREATE TABLE IF NOT EXISTS prices
                    (day TEXT, product TEXT, price REAL)""")
    conn.commit()


def store(conn, df):
    df.to_sql("prices", conn, if_exists="append", index=False)


# ---------- 3. detect ----------
def detect_anomalies(conn, day):
    hist = pd.read_sql("SELECT * FROM prices", conn)
    hist["day"] = pd.to_datetime(hist["day"])
    cutoff = pd.Timestamp(day) - pd.Timedelta(days=HISTORY_DAYS)
    recent = hist[hist["day"] >= cutoff]
    today = recent[recent["day"] == pd.Timestamp(day)]

    flags = []
    for _, row in today.iterrows():
        past = recent[(recent["product"] == row["product"]) &
                      (recent["day"] < pd.Timestamp(day))]["price"]
        if len(past) < 3:
            continue
        mean, std = past.mean(), past.std(ddof=0)
        if std == 0:
            continue
        z = (row["price"] - mean) / std
        if abs(z) >= Z_THRESHOLD:
            flags.append({
                "product": row["product"], "price": row["price"],
                "typical": round(mean, 2), "z": round(z, 1),
                "direction": "up" if z > 0 else "down",
            })
    return flags


# ---------- 4. digest ----------
def write_digest(day, flags):
    if not flags:
        return f"{day}: prices normal across {len(BASE_PRICES)} products. No anomalies."

    key = os.environ.get("ANTHROPIC_API_KEY")
    if key:
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=key)
            facts = "\n".join(
                f"{f['product']} {f['direction']} to ${f['price']} (usually ${f['typical']})"
                for f in flags)
            msg = client.messages.create(
                model="claude-haiku-4-5-20251001",
                max_tokens=200,
                messages=[{"role": "user", "content":
                    f"Write a 2-sentence shopper-facing price alert for {day}:\n{facts}"}],
            )
            return msg.content[0].text.strip()
        except Exception as e:
            print(f"LLM digest unavailable ({e}); using template.")

    parts = [f"{f['product'].replace('_', ' ')} {f['direction']} to ${f['price']:.2f} "
             f"(usually ${f['typical']:.2f})" for f in flags]
    return f"{day}: {len(flags)} price alert(s). " + "; ".join(parts) + "."


def run(day=None):
    day = day or dt.date.today()
    conn, backend = get_conn()
    init(conn)
    store(conn, ingest_today(day))
    flags = detect_anomalies(conn, day)
    digest = write_digest(day.isoformat(), flags)
    conn.commit()
    conn.close()
    print(f"[{backend}] {digest}")
    return digest


if __name__ == "__main__":
    run()
