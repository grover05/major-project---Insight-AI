"""Synthetic stand-in for the Olist master tables (same column names), for tests only.

Lets you run the chat tests, and even the whole dashboard, on a machine that does not have the
Olist CSVs:  python tests/synthetic.py   writes data/processed/*.parquet  (see STEPS.md, optional).
Never commit these parquet files: they are fake numbers.
"""
from pathlib import Path

import numpy as np
import pandas as pd

STATES = ["SP", "RJ", "MG", "BA", "RS", "PE", "CE", "PR", "SC", "GO"]
CITIES = ["sao paulo", "rio de janeiro", "belo horizonte", "salvador", "porto alegre", "recife", "curitiba"]
CATS = ["health_beauty", "bed_bath_table", "sports_leisure", "furniture_decor", "computers_accessories",
        "toys", "garden_tools", "watches_gifts", "auto", "books_general_interest"]


def make_tables(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    oid = np.array([f"o{i:05d}" for i in range(n)])
    ts = pd.Timestamp("2017-01-01") + pd.to_timedelta(rng.integers(0, 600 * 24 * 60, n), unit="m")
    status = rng.choice(["delivered", "canceled", "shipped", "unavailable"], n, p=[.965, .01, .015, .01])
    deliv = status == "delivered"
    est = rng.normal(24, 6, n).clip(8, 60)
    actual = rng.gamma(4, 3.2, n).clip(2, 55)
    late_bump = rng.random(n) < 0.06
    actual = np.where(late_bump, est + rng.uniform(1, 20, n), actual)
    delay = actual - est
    is_late = np.where(deliv, (delay > 0).astype(float), np.nan)
    p_low = np.where(delay > 0, .55, .08)
    review = np.where(rng.random(n) < p_low, rng.choice([1, 2, 3], n), rng.choice([3, 4, 5], n, p=[.1, .25, .65]))
    review = np.where(rng.random(n) < .01, np.nan, review).astype(float)
    items_value = rng.gamma(3, 40, n) + 10
    freight = items_value * rng.uniform(.03, .6, n)
    seller_state = rng.choice(STATES, n)
    cust_state = rng.choice(STATES, n, p=[.35, .12, .12, .06, .06, .05, .05, .07, .07, .05])
    orders = pd.DataFrame({
        "order_id": oid, "order_status": status,
        "customer_unique_id": [f"c{i}" for i in rng.integers(0, int(n * .9), n)],
        "customer_state": cust_state, "customer_city": rng.choice(CITIES, n),
        "purchase_date": ts.normalize(), "purchase_month": ts.to_period("M").to_timestamp(),
        "purchase_weekday": ts.day_name(), "purchase_hour": ts.hour,
        "approval_hours": rng.gamma(2, 6, n),
        "delivery_days": np.where(deliv, actual, np.nan), "estimated_days": est,
        "delay_days": np.where(deliv, delay, np.nan), "is_late": is_late,
        "review_score": pd.array(np.where(deliv, review, np.nan), dtype="Float64").astype("float").tolist(),
        "items_value": items_value, "freight_value": freight, "freight_ratio": freight / items_value,
        "order_total": items_value + freight, "payment_value": items_value + freight,
        "main_payment_type": rng.choice(["credit_card", "boleto", "voucher", "debit_card"], n, p=[.74, .19, .05, .02]),
        "max_installments": rng.choice([1, 2, 3, 4, 6, 8, 10, 12], n, p=[.5, .12, .1, .07, .07, .04, .07, .03]),
        "n_items": 1, "n_sellers": 1, "total_weight_g": rng.gamma(2, 900, n),
        "total_volume_cm3": rng.gamma(2, 4000, n),
        "same_state": (cust_state == seller_state).astype(int),
    })
    orders["customer_order_count"] = orders.groupby("customer_unique_id")["order_id"].transform("nunique")
    orders["is_repeat_customer"] = (orders["customer_order_count"] > 1).astype(int)
    seller_ids = np.array([f"seller{s:04d}{'abcdef'}" for s in range(150)])
    probs = 1 / np.arange(1, 151) ** 0.9
    items = pd.DataFrame({
        "order_id": oid, "seller_id": rng.choice(seller_ids, n, p=probs / probs.sum()),
        "seller_state": seller_state, "category": rng.choice(CATS, n),
        "price": items_value, "freight_value": freight, "review_score": orders["review_score"],
        "is_late": is_late, "delivery_days": orders["delivery_days"], "order_status": status,
        "purchase_month": orders["purchase_month"], "customer_state": cust_state,
    })
    return orders, items


if __name__ == "__main__":
    o, i = make_tables(20000)
    out = Path(__file__).resolve().parents[1] / "data" / "processed"
    out.mkdir(parents=True, exist_ok=True)
    o.to_parquet(out / "orders_master.parquet", index=False)
    i.to_parquet(out / "items_master.parquet", index=False)
    print("wrote FAKE data to", out)
