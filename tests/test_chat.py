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
sys.path.insert(0, str(Path(__file__).resolve().parent))

from chat import facts as F                      # noqa: E402
from synthetic import make_tables               # noqa: E402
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
    "how many 1 star reviews do we get": {"low_review_rate", "review_distribution"},
    "which product types get the worst ratings": "low_review_drivers",
    "how much of the product price goes on shipping": "freight_burden",
    "which categories cost the most to ship": "freight_where",
    "do expensive shipping fees lead to worse ratings": "freight_reviews",
    "which vendors perform badly": "seller_overview",
    "can i rely on these findings": "limitations",
    "which dataset did you use": "about_data",
    "what is the average revenue per customer": "dash_spend",
    "how much is the typical basket worth": "dash_spend",
    "how many shoppers have we got in total": "dash_totals",
    "which states generate the highest sales": "top_states_revenue",
    "what time of day do shoppers place orders": "when_buy",
    "what was the strongest month for sales": "revenue_trend",
    "which payment option do people choose most": "payment_methods",
    "do buyers choose to pay in parts": "installments",
    "which product types earn the most money": "top_categories_revenue",
    "which merchants earn the most": "seller_top_revenue",
    "is revenue dependent on a handful of sellers": "seller_concentration",
    "do deliveries arrive sooner than the estimate": "delivery_time",
    "what fraction of orders get cancelled": "order_status",
    "what percentage of customers give top marks": "review_distribution",
    "how do ratings drop as orders get later": "reviews_by_delay",
}

# A second set written AFTER the thresholds were tuned and never used for tuning: the honest number.
# Values may be a set when more than one stored answer is a fair reply.
FRESH = {
    "percentage of orders that were delivered after the promised date": "late_rate",
    "does shipping delay make customers rate us lower": "late_hurts_reviews",
    "what drives late delivery": "late_causes",
    "which customers come back more than once": "repeat_rate",
    "what is the typical order value": "dash_spend",
    "total sales revenue so far": "dash_totals",
    "best selling product categories": {"top_categories_items", "top_categories_revenue"},
    "how many sellers are active": {"seller_concentration", "seller_overview"},
    "what are the main payment methods": "payment_methods",
    "do people pay in installments": "installments",
    "is the dataset reliable": {"limitations", "about_data"},
    "how long does it take for a package to arrive": "delivery_time",
    "percentage of cancelled orders": "order_status",
    "share of five star ratings": "review_distribution",
    "which months have delayed orders": "late_months",
    "can we forecast which orders will be delayed": "predict_late",
    "freight as a percentage of price": "freight_burden",
    "highest rated categories": "best_reviewed_categories",
    "when do most people shop": "when_buy",
    "do a small number of sellers make most sales": "seller_concentration",
}

OFF_TOPIC = [
    "what is the weather in delhi today",
    "write me a poem about the sea",
    "who won the cricket match",
    "tell me a joke",
    "how do I cook pasta",
    "what is the capital of france",
]


def _synthetic_facts():
    o, i = make_tables()
    facts = {}
    for part in (F.delivery_facts(o), F.repeat_facts(o), F.low_review_facts(o, i), F.freight_facts(o, i),
                 F.seller_facts(o, i), F.dashboard_facts(o, i)):
        facts.update(part)
    facts.update(F.saved_output_facts(F.OUT))
    return facts


def _engine():
    facts = _synthetic_facts()
    # the Root Cause numbers come from data/processed/model_table.csv and models/*.joblib, which are not
    # available in this synthetic test, so inject placeholders ONLY so that every entry can be exercised
    facts.update(hl_rate_late=24.0, hl_rate_ok=6.5, hl_ratio=3.7, hl_orders=9000, hl_share_of_orders=9.5,
                 hl_share_of_late=27.0, hl_top10_share=8.0, promise_short_rate=22.0, promise_long_rate=5.0,
                 promise_small_share=48.0, lift10=40.0, lift20=59.0)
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


def _evaluate(eng, questions, label):
    """Three honest numbers: wrong direct answers (must be 0), direct-answer rate, and top-3 coverage
    (the right entry is at least offered). Wrong-but-confident answers are the failure that matters."""
    wrong_direct, not_offered, direct_ok = [], [], 0
    for q, want in questions.items():
        ok = want if isinstance(want, (set, frozenset)) else {want}
        r = eng.ask(q)
        offered = {a[0] for a in r.alternatives} | ({r.entry["id"]} if r.entry else set())
        if r.kind == "answer" and r.entry["id"] not in ok:
            wrong_direct.append((q, sorted(ok), r.entry["id"], round(r.score, 2)))
        elif r.kind == "answer":
            direct_ok += 1
        if not (ok & offered):
            not_offered.append((q, sorted(ok), sorted(offered)))
    n = len(questions)
    print(f"  [{label}] {n} questions: answered directly and correctly {direct_ok}, "
          f"right entry offered {n - len(not_offered)}, wrong direct answers {len(wrong_direct)}")
    for w in wrong_direct + not_offered:
        print("     ", w)
    return wrong_direct, not_offered


def test_held_out_questions():
    eng = _engine()
    wrong, missed = _evaluate(eng, HELD_OUT, "dev set")
    assert not wrong, f"confident wrong answers: {wrong}"
    assert len(HELD_OUT) - len(missed) >= 0.9 * len(HELD_OUT), f"right entry not offered: {missed}"


def test_fresh_questions():
    eng = _engine()
    wrong, missed = _evaluate(eng, FRESH, "fresh set")
    assert not wrong, f"confident wrong answers: {wrong}"
    assert len(FRESH) - len(missed) >= 0.8 * len(FRESH), f"right entry not offered: {missed}"


def test_topic_menu():
    """Every available question can be reached from a topic button, and topics/sub-headings are well formed."""
    from chat.catalog import TOPICS
    eng = _engine()
    names = [t["name"] for t in TOPICS]
    menu = {m[0]: m[3] for m in eng.topic_menu()}
    assert set(menu) <= set(names) and len(menu) >= 5, menu
    reachable = set()
    for t in menu:
        groups = eng.topic_questions(t)
        assert groups, t
        for g, qs in groups:
            assert g and qs, (t, g)
            reachable.update(eid for eid, _ in qs)
    assert reachable == {e["id"] for e in eng.active_entries()}, "some answers are not reachable from any topic"
    for e in CATALOG:
        assert e["topics"] and all(tp in names for tp, _ in e["topics"]), f"{e['id']}: bad topics"
        assert len(e["questions"]) >= 4, f"{e['id']}: add more phrasings"
    print("  topic menu:", {t: menu[t] for t in menu})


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
