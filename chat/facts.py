"""Step 1 - the facts the chat is allowed to quote.

Every number the chat shows is computed HERE, from the same tables and with the
same formulas as the Streamlit pages, then saved to outputs/chat_facts.json.
The chat never calculates anything at question time and never invents a number:
if a fact is missing, the answers that need it are switched off.

Scope = the pages' default view: delivered orders, full date range, no state filter.
(The Root Cause page is always full-dataset; its facts come from saved outputs/*.csv
and data/processed/model_table.csv.)
"""
from __future__ import annotations

import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "outputs"
PROC = BASE / "data" / "processed"
FACTS_PATH = OUT / "chat_facts.json"

MIN_STATE_ORDERS = 20     # same thresholds as the pages
MIN_ITEMS = 30
MIN_SELLER_ORDERS = 5
PEAK = 1.5
FREIGHT_BINS = [-np.inf, 5, 10, 20, 40, np.inf]
FREIGHT_LABELS = ["0–5%", "5–10%", "10–20%", "20–40%", "40%+"]

PLAIN = {  # SHAP feature names -> plain English
    "promised_days": "the promised delivery window",
    "month": "the month of purchase",
    "customer_state": "the customer's state",
    "distance_km": "seller-to-customer distance",
    "slack_days": "the seller's shipping-deadline buffer",
    "freight": "freight cost",
    "same_state": "whether seller and customer share a state",
}


def _plain(name: str) -> str:
    return PLAIN.get(name, name.replace("_", " "))


def _ok(x) -> bool:
    return x is not None and not (isinstance(x, float) and (math.isnan(x) or math.isinf(x)))


def _clean(d: dict) -> dict:
    """Drop NaN/None so that 'missing' is explicit and entries needing it switch off."""
    out = {}
    for k, v in d.items():
        if isinstance(v, np.integer):
            v = int(v)
        elif isinstance(v, np.floating):
            v = float(v)
        if _ok(v):
            out[k] = v
    return out


def _ranked(rows, fmt) -> str:
    return ", ".join(fmt(r) for r in rows)


# ----------------------------------------------------------------- page facts
def delivery_facts(orders: pd.DataFrame) -> dict:
    """Mirrors pages/1_Delivery_Investigation.py"""
    d = orders[orders["order_status"] == "delivered"]
    delivered = d[d["delivery_days"].notna()]
    if delivered.empty:
        return {}
    rev = delivered[delivered["review_score"].notna()].copy()
    rev["review_score"] = rev["review_score"].astype(float)
    f = {
        "del_orders": len(delivered),
        "del_late_rate": delivered["is_late"].mean() * 100,
        "del_avg_days": delivered["delivery_days"].mean(),
        "del_avg_review": rev["review_score"].mean() if len(rev) else np.nan,
        "del_low_rate": (rev["review_score"] <= 2).mean() * 100 if len(rev) else np.nan,
    }
    if len(rev):
        on, late = rev[rev["is_late"] == 0], rev[rev["is_late"] == 1]
        if len(on) and len(late):
            f["del_review_ontime"] = on["review_score"].mean()
            f["del_review_late"] = late["review_score"].mean()
            f["del_review_gap"] = f["del_review_ontime"] - f["del_review_late"]
            f["del_low_ontime"] = (on["review_score"] <= 2).mean() * 100
            f["del_low_late"] = (late["review_score"] <= 2).mean() * 100

    st = delivered.groupby("customer_state").agg(
        orders=("order_id", "nunique"), late=("is_late", "mean")).reset_index()
    st = st[st["orders"] >= MIN_STATE_ORDERS].sort_values("late", ascending=False).head(5)
    if len(st):
        f["del_top_states"] = _ranked(st.itertuples(), lambda r: f"{r.customer_state} ({r.late * 100:.1f}%)")

    m = delivered.assign(purchase_month=pd.to_datetime(delivered["purchase_month"])) \
        .groupby("purchase_month").agg(n=("order_id", "size"), late=("is_late", "mean"))
    m = m[m["n"] >= 300]
    avg = delivered["is_late"].mean()
    peaks = m[m["late"] >= PEAK * avg].sort_index()
    f["del_peak_months"] = ", ".join(i.strftime("%b %Y") for i in peaks.index) if len(peaks) else "none stand out"

    route = np.where(delivered["same_state"].fillna(0).astype(int) == 1, "same", "cross")
    r = delivered.assign(route=route).groupby("route")["is_late"].mean() * 100
    if {"same", "cross"} <= set(r.index):
        f["route_same_late"], f["route_cross_late"] = r["same"], r["cross"]
    return _clean(f)


def repeat_facts(orders: pd.DataFrame) -> dict:
    """Mirrors pages/2_Repeat_Purchase.py"""
    o = orders[orders["order_status"] == "delivered"]
    if o.empty:
        return {}
    c = o.groupby("customer_unique_id").agg(
        orders=("order_id", "nunique"), revenue=("items_value", "sum")).reset_index()
    c["repeat"] = c["orders"] > 1
    flag = c.set_index("customer_unique_id")["repeat"]
    f = {
        "rep_customers": len(c),
        "rep_repeaters": int(c["repeat"].sum()),
        "rep_rate": c["repeat"].mean() * 100,
        "rep_order_share": o["customer_unique_id"].map(flag).mean() * 100,
        "rep_avg_orders": c["orders"].mean(),
    }
    if c["repeat"].any() and (~c["repeat"]).any():
        f["rep_rev_repeat"] = c.loc[c["repeat"], "revenue"].mean()
        f["rep_rev_once"] = c.loc[~c["repeat"], "revenue"].mean()
    return _clean(f)


def low_review_facts(orders: pd.DataFrame, items: pd.DataFrame) -> dict:
    """Mirrors pages/3_Low_Review_Drivers.py"""
    o = orders[orders["order_status"] == "delivered"]
    rev = o[o["review_score"].notna()].copy()
    if rev.empty:
        return {}
    rev["review_score"] = rev["review_score"].astype(float)
    rev["low"] = rev["review_score"] <= 2
    f = {"low_reviewed": len(rev), "low_count": int(rev["low"].sum()),
         "low_rate": rev["low"].mean() * 100, "low_avg": rev["review_score"].mean()}
    fr = rev["freight_ratio"].replace([np.inf, -np.inf], np.nan)
    band = pd.cut(fr, bins=[-np.inf, .05, .10, .20, .40, np.inf], labels=FREIGHT_LABELS)
    b = rev.assign(band=band).dropna(subset=["band"]).groupby("band", observed=True)["low"].mean() * 100
    if len(b):
        f["low_worst_band"], f["low_worst_band_rate"] = str(b.idxmax()), b.max()
        f["low_best_band"], f["low_best_band_rate"] = str(b.idxmin()), b.min()
    if "category" in items.columns and not items.empty:
        it = items[items["order_id"].isin(o["order_id"])]
        cat = it.merge(rev[["order_id", "low"]].drop_duplicates("order_id"), on="order_id") \
            .groupby("category").agg(n=("order_id", "size"), rate=("low", "mean")).reset_index()
        cat = cat[cat["n"] >= MIN_ITEMS].nlargest(3, "rate")
        if len(cat):
            f["low_top_categories"] = _ranked(cat.itertuples(), lambda r: f"{r.category} ({r.rate * 100:.0f}%)")
    return _clean(f)


def freight_facts(orders: pd.DataFrame, items: pd.DataFrame) -> dict:
    """Mirrors pages/4_Freight_Impact.py"""
    o = orders[orders["order_status"] == "delivered"]
    v = o[(o["items_value"] > 0) & o["freight_value"].notna()].copy()
    if v.empty:
        return {}
    v["share"] = v["freight_value"] / v["items_value"] * 100
    f = {"fr_orders": len(v), "fr_total": v["freight_value"].sum(),
         "fr_avg": v["freight_value"].mean(), "fr_median_share": v["share"].median()}
    it = items[items["order_id"].isin(o["order_id"])]
    if not it.empty:
        c = it.groupby("category").agg(val=("price", "sum"), fr=("freight_value", "sum"),
                                       n=("order_id", "size")).reset_index()
        c["share"] = c["fr"] / c["val"].replace(0, np.nan) * 100
        c = c[c["n"] >= MIN_ITEMS].nlargest(3, "share")
        if len(c):
            f["fr_top_categories"] = _ranked(c.itertuples(), lambda r: f"{r.category} ({r.share:.0f}%)")
    s = v.groupby("customer_state").agg(n=("order_id", "nunique"), share=("share", "mean")).reset_index()
    s = s[s["n"] >= MIN_STATE_ORDERS].nlargest(3, "share")
    if len(s):
        f["fr_top_states"] = _ranked(s.itertuples(), lambda r: f"{r.customer_state} ({r.share:.0f}%)")
    r = v[v["review_score"].notna()].copy()
    if len(r):
        r["band"] = pd.cut(r["share"], bins=FREIGHT_BINS, labels=FREIGHT_LABELS)
        rb = r.groupby("band", observed=True)["review_score"].apply(lambda x: x.astype(float).mean())
        if len(rb) >= 2:
            f["fr_rev_low_band"], f["fr_rev_low_label"] = rb.iloc[0], str(rb.index[0])
            f["fr_rev_high_band"], f["fr_rev_high_label"] = rb.iloc[-1], str(rb.index[-1])
    return _clean(f)


def seller_facts(orders: pd.DataFrame, items: pd.DataFrame) -> dict:
    """Mirrors pages/5_Seller_Performance.py (default threshold: 5 orders)"""
    o = orders[orders["order_status"] == "delivered"]
    it = items[items["order_id"].isin(o["order_id"])]
    if it.empty or "seller_id" not in it.columns:
        return {}
    om = o[["order_id", "delivery_days", "is_late", "review_score"]].drop_duplicates("order_id")
    so = it[["seller_id", "order_id"]].drop_duplicates().merge(om, on="order_id", how="left")
    g = it.groupby("seller_id").agg(orders=("order_id", "nunique"), revenue=("price", "sum")).reset_index()
    out = so.groupby("seller_id").agg(late=("is_late", "mean"),
                                      rev=("review_score", lambda x: x.astype(float).mean())).reset_index()
    g = g.merge(out, on="seller_id", how="left")
    q = g[g["orders"] >= MIN_SELLER_ORDERS]
    if q.empty:
        return {}
    qo = so[so["seller_id"].isin(q["seller_id"])]
    f = {"sel_all": len(g), "sel_qualified": len(q), "sel_min": MIN_SELLER_ORDERS,
         "sel_revenue": q["revenue"].sum(), "sel_late_rate": qo["is_late"].mean() * 100,
         "sel_avg_review": q["rev"].mean()}
    worst = q.nlargest(3, "late")
    f["sel_worst_late"] = _ranked(worst.itertuples(), lambda r: f"{str(r.seller_id)[:8]}… ({r.late * 100:.0f}%)")
    return _clean(f)


# ------------------------------------------------- main dashboard facts (app.py)
PAY_LABEL = {"credit_card": "credit card", "boleto": "boleto (bank slip)",
             "debit_card": "debit card", "voucher": "voucher"}


def _money(x: float) -> str:
    """Same style as fmt_money() in app.py."""
    if x >= 1e6:
        return f"R$ {x / 1e6:,.2f}M"
    if x >= 1e3:
        return f"R$ {x / 1e3:,.1f}K"
    return f"R$ {x:,.0f}"


def dashboard_facts(orders: pd.DataFrame, items: pd.DataFrame) -> dict:
    """Mirrors app.py at its default filters (delivered orders, full date range, all states)."""
    df = orders[orders["order_status"] == "delivered"]
    if df.empty:
        return {}
    f = {}
    revenue, n_cust = df["items_value"].sum(), df["customer_unique_id"].nunique()
    f.update(dash_orders=len(df), dash_customers=n_cust, dash_revenue_fmt=_money(revenue),
             dash_aov=df["items_value"].mean(), dash_rev_per_customer=revenue / n_cust)

    mo = df.groupby("purchase_month").agg(revenue=("items_value", "sum"), orders=("order_id", "count"))
    top = mo["revenue"].idxmax()
    f.update(rev_peak_month=pd.Timestamp(top).strftime("%B %Y"), rev_peak_fmt=_money(mo.loc[top, "revenue"]),
             rev_peak_orders=int(mo.loc[top, "orders"]))

    pay = df.groupby("main_payment_type")["payment_value"].sum().sort_values(ascending=False)
    if pay.sum() > 0:
        f["pay_top"] = ", ".join(f"{PAY_LABEL.get(k, k)} ({v / pay.sum() * 100:.0f}%)" for k, v in pay.head(3).items())
    inst = df["max_installments"].dropna()
    if len(inst):
        f.update(inst_single_pct=(inst <= 1).mean() * 100, inst_6plus_pct=(inst >= 6).mean() * 100)

    st_rev = df.groupby("customer_state")["items_value"].sum().sort_values(ascending=False)
    f["dash_top_states_rev"] = ", ".join(f"{k} ({_money(v)}, {v / revenue * 100:.0f}%)" for k, v in st_rev.head(5).items())
    city = df.groupby("customer_city")["items_value"].sum().nlargest(5)
    f["dash_top_cities_rev"] = ", ".join(f"{str(k).title()} ({_money(v)})" for k, v in city.items())

    wd, hr = df["purchase_weekday"].value_counts(), df["purchase_hour"].value_counts()
    h = int(hr.idxmax())
    f.update(buy_top_day=str(wd.idxmax()), buy_top_day_pct=wd.max() / wd.sum() * 100, buy_low_day=str(wd.idxmin()),
             buy_top_hour=f"{h:02d}:00-{(h + 1) % 24:02d}:00")

    it = items[items["order_id"].isin(df["order_id"])]
    if not it.empty:
        cat = it.groupby("category").agg(revenue=("price", "sum"), sold=("order_id", "count"),
                                         rev=("review_score", lambda x: x.astype(float).mean())).reset_index()
        nm = lambda c: str(c).replace("_", " ")
        f["prod_top_revenue"] = ", ".join(f"{nm(r.category)} ({_money(r.revenue)})" for r in cat.nlargest(5, "revenue").itertuples())
        f["prod_top_items"] = ", ".join(f"{nm(r.category)} ({r.sold:,} items)" for r in cat.nlargest(5, "sold").itertuples())
        sub = cat[cat["sold"] >= 100].dropna(subset=["rev"]).nlargest(3, "rev")
        if len(sub):
            f["prod_best_reviewed"] = ", ".join(f"{nm(r.category)} ({r.rev:.2f})" for r in sub.itertuples())
        sellers = it.groupby("seller_id")["price"].sum().sort_values(ascending=False)
        n = len(sellers)
        cum = sellers.cumsum() / sellers.sum() * 100
        idx = int(np.abs(np.arange(1, n + 1) / n * 100 - 20).argmin())     # same rule as the page's caption
        f.update(dash_active_sellers=n, dash_top20_share=float(cum.values[idx]),
                 dash_top1_share=sellers.iloc[0] / sellers.sum() * 100,
                 dash_top_sellers=", ".join(f"{str(k)[:8]}… ({_money(v)})" for k, v in sellers.head(3).items()))

    deliv = df[df["delivery_days"].notna()]
    if len(deliv):
        f.update(dash_avg_days=deliv["delivery_days"].mean(), dash_est_days=deliv["estimated_days"].mean())
        f["dash_buffer_days"] = f["dash_est_days"] - f["dash_avg_days"]
        dl = deliv[deliv["review_score"].notna()].copy()
        if len(dl):
            r = dl.assign(route=np.where(dl["same_state"] == 1, "same", "cross")).groupby("route")["delivery_days"].mean()
            if {"same", "cross"} <= set(r.index):
                f["dash_route_same_days"], f["dash_route_cross_days"] = r["same"], r["cross"]
            dl["bucket"] = pd.cut(dl["delay_days"], bins=[-np.inf, -7, 0, 3, 7, np.inf],
                                  labels=["early7", "ontime", "late13", "late47", "late7p"])
            bk = dl.groupby("bucket", observed=True)["review_score"].apply(lambda x: x.astype(float).mean())
            for k, v in bk.items():
                f[f"bk_{k}"] = v

    rv = df[df["review_score"].notna()]["review_score"].astype(float)
    if len(rv):
        f.update(rev_5_pct=(rv == 5).mean() * 100, rev_4_pct=(rv == 4).mean() * 100, rev_1_pct=(rv == 1).mean() * 100)

    sh = orders["order_status"].value_counts(normalize=True) * 100     # the page's chart ignores the status filter
    f["status_delivered_pct"] = sh.get("delivered", np.nan)
    f["status_canceled_pct"] = sh.get("canceled", np.nan)
    return _clean(f)


# ----------------------------------------------------- saved-output facts (steps 01-03)
def saved_output_facts(out: Path = OUT) -> dict:
    f = {}
    try:
        est = pd.read_csv(out / "causal_estimates.csv")

        def e(outcome, key):
            return float(est[(est.outcome == outcome) & est.method.str.contains(key)]["effect"].iloc[0])
        f["causal_stars_naive"] = abs(e("review_score", "Naive"))
        f["causal_stars_adj"] = abs(e("review_score", "regression"))
        f["causal_stars_ps"] = abs(e("review_score", "propensity"))
        f["causal_low_pp"] = e("low_review", "regression") * 100
    except Exception:
        pass
    try:
        d = pd.read_csv(out / "causal_delay_dose_response.csv").set_index("group")["stars_change"].abs()
        f.update(dose_1_3=d["1-3 days late"], dose_4_7=d["4-7 days late"],
                 dose_8_14=d["8-14 days late"], dose_15p=d["15+ days late"])
    except Exception:
        pass
    try:
        m = pd.read_csv(out / "ml_metrics.csv")
        h = m[(m.model == "Hist Gradient Boosting") & (m.set == "test")].set_index("split")
        b = m[(m.model.str.startswith("Baseline")) & (m.set == "test")].set_index("split")
        f.update(ml_auc_random=h.loc["random split", "roc_auc"], ml_auc_time=h.loc["time-based split", "roc_auc"],
                 ml_precision=h.loc["random split", "precision_late"] * 100,
                 ml_recall=h.loc["random split", "recall_late"] * 100,
                 ml_baseline_acc=b.loc["random split", "accuracy"] * 100)
    except Exception:
        pass
    try:
        s = pd.read_csv(out / "shap_importance_grouped.csv", index_col=0)["mean_abs_shap"].head(4)
        f["shap_top"] = ", ".join(_plain(n) for n in s.index)
        f["shap_top1"] = _plain(s.index[0])
    except Exception:
        pass
    return _clean(f)


def model_table_facts(path: Path = PROC / "model_table.csv") -> dict:
    """Mirrors the Root Cause page's 'Where do late deliveries come from?' (needs step 01)."""
    if not path.exists():
        return {}
    df = pd.read_csv(path, parse_dates=["order_delivered_carrier_date", "ship_limit"])
    n_late = int(df["is_late"].sum())
    hl = (df["order_delivered_carrier_date"] > df["ship_limit"]).astype(float)
    hl[df["order_delivered_carrier_date"].isna()] = np.nan
    d = df.assign(hl=hl).dropna(subset=["hl"])
    g = d.groupby("hl")["is_late"].agg(["mean", "sum", "count"])
    f = {}
    if {0.0, 1.0} <= set(g.index):
        f.update(hl_rate_ok=g.loc[0.0, "mean"] * 100, hl_rate_late=g.loc[1.0, "mean"] * 100,
                 hl_ratio=g.loc[1.0, "mean"] / g.loc[0.0, "mean"], hl_orders=int(g.loc[1.0, "count"]),
                 hl_share_of_orders=g.loc[1.0, "count"] / len(d) * 100,
                 hl_share_of_late=g.loc[1.0, "sum"] / n_late * 100)
    pb = pd.cut(df["promised_days"], [0, 15, 20, 25, 30, 40, 400],
                labels=["15 days or less", "16-20", "21-25", "26-30", "31-40", "Over 40"])
    pr = df.groupby(pb, observed=True)["is_late"].mean() * 100
    if "15 days or less" in pr.index and "31-40" in pr.index:
        f.update(promise_short_rate=pr["15 days or less"], promise_long_rate=pr["31-40"])
    f["promise_small_share"] = (df.loc[df["is_late"] == 1, "delay_days"] <= 3).mean() * 100
    try:
        sel = d[d["hl"] == 1].groupby("seller_id").agg(late_handovers=("is_late", "size"))
        sel = sel.join(df.groupby("seller_id").size().rename("orders"))
        sel = sel[sel["orders"] >= 50].sort_values("late_handovers", ascending=False).head(10)
        f["hl_top10_share"] = sel["late_handovers"].sum() / max(int(d["hl"].sum()), 1) * 100
    except Exception:
        pass
    return _clean(f)


def model_lift_facts(base: Path = BASE) -> dict:
    """Same calculation as root_cause_tab.model_lift(): share of late orders caught when only the
    riskiest 10% / 20% of test orders are checked. Needs the saved model from step 01."""
    try:
        import joblib
        bundle = joblib.load(base / "models" / "hgb_late_delivery.joblib")
        X = pd.read_csv(base / "data" / "processed" / "X_test.csv")
        y = pd.read_csv(base / "data" / "processed" / "y_test.csv").iloc[:, 0].to_numpy()
        order = np.argsort(-bundle["model"].predict_proba(X)[:, 1])
        return _clean({"lift10": y[order[: int(len(order) * .10)]].sum() / y.sum() * 100,
                       "lift20": y[order[: int(len(order) * .20)]].sum() / y.sum() * 100})
    except Exception:
        return {}


# ----------------------------------------------------------------------- public API
def build_facts(orders: pd.DataFrame, items: pd.DataFrame) -> dict:
    facts = {}
    for part in (delivery_facts(orders), repeat_facts(orders), low_review_facts(orders, items),
                 freight_facts(orders, items), seller_facts(orders, items), dashboard_facts(orders, items),
                 saved_output_facts(), model_table_facts(), model_lift_facts()):
        facts.update(part)
    facts["_meta"] = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "scope": "delivered orders, full date range, no state filter"}
    return facts


def save_facts(facts: dict, path: Path = FACTS_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(facts, indent=2, default=str), encoding="utf-8")
    return path


def load_facts(path: Path = FACTS_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
