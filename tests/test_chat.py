"""Step 6 - tests. Run from the project folder:

    python tests/test_chat.py          (prints a report)
    pytest tests/test_chat.py          (if you use pytest)

The matching tests use questions that are NOT written in the catalog, so they measure whether the
chat understands new wording, not whether it memorised the list. Add the real questions your
mentor/classmates ask to HELD_OUT and OFF_TOPIC as you collect them.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from chat import facts as F                      # noqa: E402
from chat.catalog import CATALOG                  # noqa: E402
from chat.engine import ChatEngine                # noqa: E402

HELD_OUT = {  # question people might type -> entry id it should reach
    "what fraction of our parcels get there after the promised day": "late_rate",
    "do delayed shipments get lower star ratings": "late_hurts_reviews",
    "is a 10 day delay worse than a 2 day delay for reviews": "delay_dose",
    "average stars late versus punctual orders": "reviews_late_vs_ontime",
    "what is causing our shipping delays": "late_causes",
    "are sellers slow to hand parcels to the courier": "seller_handover",
    "is the estimated delivery date too optimistic": "promise_tight",
    "which states are the slowest to receive orders": "late_regions",
    "which months are the worst for late orders": "late_months",
    "are orders going to a different state slower": "route_type",
    "what actions do you recommend to fix delays": "what_to_do",
    "can machine learning forecast late orders": "predict_late",
    "which inputs matter most to the late prediction model": "model_drivers",
    "what proportion of shoppers purchase again": "repeat_rate",
    "do returning buyers spend more money": "repeat_value",
    "how many 1 star reviews do we get": "low_review_rate",
    "which product types get the worst ratings": "low_review_drivers",
    "how much of the product price goes on shipping": "freight_burden",
    "which categories cost the most to ship": "freight_where",
    "do expensive shipping fees lead to worse ratings": "freight_reviews",
    "which vendors perform badly": "seller_overview",
    "can i rely on these findings": "limitations",
    "which dataset did you use": "about_data",
}

OFF_TOPIC = [
    "what is the weather in delhi today",
    "write me a poem about the sea",
    "who won the cricket match",
    "tell me a joke",
    "how do I cook pasta",
    "what is the capital of france",
]


def synthetic_data(n=6000, seed=0):
    rng = np.random.default_rng(seed)
    states = ["SP", "RJ", "MG", "BA", "RS", "PE", "CE", "PR"]
    cats = ["toys", "furniture", "books", "health", "computers", "garden"]
    oid = [f"o{i}" for i in range(n)]
    purchase = pd.Timestamp("2017-01-01") + pd.to_timedelta(rng.integers(0, 600, n), unit="D")
    late = (rng.random(n) < 0.09).astype(float)
    review = np.where(late == 1, rng.choice([1, 2, 3, 4, 5], n, p=[.3, .2, .2, .15, .15]),
                      rng.choice([1, 2, 3, 4, 5], n, p=[.04, .03, .1, .25, .58])).astype(float)
    items_value = rng.gamma(3, 40, n) + 10
    freight = items_value * rng.uniform(.03, .6, n)
    orders = pd.DataFrame({
        "order_id": oid, "order_status": "delivered",
        "customer_unique_id": [f"c{i}" for i in rng.integers(0, int(n * .9), n)],
        "customer_state": rng.choice(states, n), "purchase_date": purchase.normalize(),
        "purchase_month": purchase.to_period("M").to_timestamp(),
        "delivery_days": rng.uniform(3, 30, n), "is_late": late, "review_score": review,
        "items_value": items_value, "freight_value": freight, "freight_ratio": freight / items_value,
        "same_state": rng.integers(0, 2, n),
    })
    seller = rng.integers(0, 120, n)
    items = pd.DataFrame({
        "order_id": oid, "seller_id": [f"seller{s:04d}abcdef" for s in seller],
        "seller_state": rng.choice(states, n), "category": rng.choice(cats, n),
        "price": items_value, "freight_value": freight,
    })
    return orders, items


def test_facts(repo_outputs=None):
    o, i = synthetic_data()
    facts = {}
    for part in (F.delivery_facts(o), F.repeat_facts(o), F.low_review_facts(o, i),
                 F.freight_facts(o, i), F.seller_facts(o, i)):
        facts.update(part)
    facts.update(F.saved_output_facts(repo_outputs or F.OUT))
    return facts


def _engine():
    facts = test_facts()
    # the Root Cause numbers come from data/processed/model_table.csv and models/*.joblib, which are not
    # available in this synthetic test, so inject placeholders ONLY so that every entry can be exercised
    facts.update(hl_rate_late=24.0, hl_rate_ok=6.5, hl_ratio=3.7, hl_orders=9000, hl_share_of_orders=9.5,
                 hl_share_of_late=27.0, promise_short_rate=22.0, promise_long_rate=5.0, promise_small_share=48.0,
                 lift10=40.0, lift20=59.0)
    return ChatEngine(facts)


def test_all_entries_render():
    eng = _engine()
    for e in CATALOG:
        r = eng.answer_for(e["id"])
        assert r.kind == "answer", f"{e['id']} did not render: missing {eng.missing_facts(e)}"
        assert "{" not in r.text and "nan" not in r.text.lower(), f"{e['id']}: bad text -> {r.text}"


def test_missing_fact_switches_entry_off():
    eng = ChatEngine({"del_orders": 10})
    assert eng.answer_for("late_rate").kind == "unavailable"


def test_held_out_questions():
    """Three honest numbers: wrong direct answers (must be 0), direct-answer rate, and top-3 coverage
    (the right entry is at least offered). Wrong-but-confident answers are the failure that matters."""
    eng = _engine()
    wrong_direct, not_offered, direct_ok = [], [], 0
    for q, want in HELD_OUT.items():
        r = eng.ask(q)
        offered = [a[0] for a in r.alternatives] + ([r.entry["id"]] if r.entry else [])
        if r.kind == "answer" and r.entry["id"] != want:
            wrong_direct.append((q, want, r.entry["id"], round(r.score, 2)))
        elif r.kind == "answer":
            direct_ok += 1
        if want not in offered:
            not_offered.append((q, want, [a[0] for a in r.alternatives]))
    n = len(HELD_OUT)
    print(f"  answered directly and correctly: {direct_ok}/{n}")
    print(f"  right entry offered (answer or 'did you mean'): {n - len(not_offered)}/{n}")
    print(f"  wrong direct answers: {len(wrong_direct)}")
    for w in wrong_direct + not_offered:
        print("   ", w)
    assert not wrong_direct, f"confident wrong answers: {wrong_direct}"
    assert n - len(not_offered) >= 0.9 * n, f"right entry not offered: {not_offered}"


def test_off_topic_is_refused():
    eng = _engine()
    for q in OFF_TOPIC:
        r = eng.ask(q)
        assert r.kind in ("none", "suggest"), f"'{q}' should not be answered, got {r.kind} {r.entry and r.entry['id']}"
        assert r.kind != "answer"


def test_every_number_comes_from_facts():
    """The answer text may only change when the facts change."""
    eng = _engine()
    a = eng.answer_for("late_rate").text
    eng.facts["del_late_rate"] = 50.0
    b = eng.answer_for("late_rate").text
    assert a != b and "50.0%" in b


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_") and name != "test_facts" and callable(fn):
            fn()
            print("ok  ", name)
