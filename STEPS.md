# Insight AI chat: integration steps

Idea: the chat never writes answers. It matches a question to a stored question and shows the stored answer
with numbers from `outputs/chat_facts.json`, plus the page it came from.

## Files (copy into the repo root, keeping the folders)

```
chat/__init__.py          package marker
chat/facts.py             Step 1  every number the chat may quote (mirrors the page formulas)
chat/catalog.py           Step 2  the stored questions + answers (the only thing you edit to add questions)
chat/engine.py            Step 3  matcher: answer / "did you mean" / "I don't have that"
pages/6_Ask_Insight_AI.py Step 4  the Streamlit chat page
chat/llm_router.py        Step 5  OPTIONAL: an LLM only picks a stored question id, never writes text
tests/test_chat.py        Step 6  tests on synthetic data
04_build_chat_facts.py    Step 1b builds outputs/chat_facts.json
```

## Order

1. `pip install scikit-learn` (the matcher uses it; `requirements.txt` should also list scikit-learn, shap, dowhy, joblib and matplotlib, which the existing scripts already import).
2. Run the existing pipeline as before (`01`, `02`, `03`), then `streamlit run app.py` once so the parquet files exist.
3. `python 04_build_chat_facts.py` (re-run whenever data or results change).
4. `python tests/test_chat.py`
5. `streamlit run app.py` -> open **Ask Insight AI** in the sidebar.
6. Verify the facts against the pages (see below) before the demo.

## Verify against the pages (do this once, with the real data)

Open `outputs/chat_facts.json` and compare with what the pages show at their default filters:

| fact | should match |
|---|---|
| `del_late_rate` | README: 8.1% (7,826 of 96,470) and the Delivery Investigation KPI |
| `causal_stars_adj`, `causal_low_pp` | Root Cause page: about 1.7 stars, about 45 points |
| `hl_ratio`, `hl_share_of_late` | Root Cause page, "Sellers handing over to the carrier late" |
| `lift20` | Root Cause page, "Early warning" (about 59%) |
| `rep_rate`, `low_rate`, `sel_late_rate` | the KPI rows on those pages |

If one differs, fix the formula in `chat/facts.py`; do not edit the number by hand.

## Adding a question later

Add one dict to `CATALOG` in `chat/catalog.py`: `id`, `title`, `page`, `page_file`, `section`, `scope`, 5-8 `questions`
(different wordings), the `answer` with `{fact:format}` placeholders, `requires` (the fact names), `caveat`. If it needs a
new number, add it in `chat/facts.py`. `chat_unanswered.csv` in `outputs/` lists what people asked that had no match, which is
your to-do list for new pages and phrasings.

## What the tests measure (synthetic data, 23 unseen paraphrases)

- wrong direct answers: **0** (this is the one that matters)
- right entry shown (answered or offered as "did you mean"): **22/23**
- answered directly without a click: **12/23**; off-topic questions are refused (6/6)

About half of reworded questions need one click on a "did you mean" button. That is deliberate: the matcher only answers
directly when it is clearly ahead. To raise the direct rate, add the real phrasings you collect to each entry's `questions`,
or turn on Step 5 (set `ANTHROPIC_API_KEY`, add `anthropic` to requirements). Step 5 was not run here (no API access), so test it
with 10-15 questions first.

## Known limits (say these in the viva)

- Chat answers use the pages' default view (delivered orders, full date range). If someone filters a page, its numbers differ;
  every answer states its scope.
- `facts.py` re-computes the page numbers rather than importing them, so the two can drift if a page formula changes.
  The verification table above is the guard.
- Retrieval over about 20 stored questions: anything outside them gets "I don't have a verified answer", not a guess.

## Pages: what I would add or fix before the endsem

Fix (small):
- Two pages start with `1_` (`1_Delivery_Investigation.py` and `1_Root_Cause_and_Fixes.py`), so their order in the sidebar is
  ambiguous. Renumber (for example Root Cause = 1, Delivery = 2, ... Ask = 7), then update `page_file` in `chat/catalog.py`.
- `requirements.txt` is missing packages the scripts import (see step 1).

Add (these are the questions a non-tech user will ask that no page can answer yet; ranked by value):
1. **Model and explanation page** (SHAP bar and beeswarm, the ROC-AUC table, "riskiest 20% catches 59%"). The SHAP plots are saved in
   `outputs/` but no page shows them, so "what makes an order late?" currently points to an image, not a page.
2. **Sales and category page** (revenue over time, top categories, average order value). "What sells best?" and "how is revenue trending?"
   are the most natural first questions, and the data (`items_master`, `purchase_month`) is already there.
3. **Payments page** (payment type, instalments). `main_payment_type`, `payment_value` and `max_installments` exist; `app.py` only shows one pie.
4. **Orders and cancellations page** (status mix, approval time). `order_status` and `approval_hours` are loaded but not analysed.
5. **Review comments** (comment rate, low-score orders with and without comments). `has_comment` exists. This partly answers the
   "we only see the score" limitation without needing NLP.
For each new page, add its facts to `chat/facts.py` and 2-3 entries to `chat/catalog.py`.
