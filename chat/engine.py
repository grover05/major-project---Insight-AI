"""Step 3 - the chat engine: find the catalog entry that matches a question and fill in its facts.

Nothing here generates text. The engine only
  1. scores the question against every phrase in the catalog (TF-IDF, words + characters, so small
     typos still match),
  2. decides: answer / "did you mean" / "I don't have that",
  3. fills the stored answer with numbers from chat_facts.json.
A question with no good match gets a refusal plus suggestions, never a guess.
"""
from __future__ import annotations

import csv
import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

from .catalog import CATALOG, TOPICS
from .facts import OUT, load_facts

T_ANSWER = 0.60      # direct answer only when very sure; the topic buttons are the main route, typing is the shortcut
T_SUGGEST = 0.12     # between the two: ask "did you mean ...?" (generous: suggesting is harmless)
MARGIN = 0.15        # ...and clearly ahead of the runner-up (a wrong direct answer is the worst failure)
UNANSWERED_LOG = OUT / "chat_unanswered.csv"

_SYN = {  # tiny vocabulary bridge between everyday words and the words used on the pages (order matters)
    r"\bshipping (delays?|times?)\b|\bdelayed (shipments?|orders?|deliver\w+)\b": "late deliveries",
    r"\bshipping (cost|costs|fee|fees|charges?)\b|\bdelivery (fee|fees|charges?)\b|\bcost to ship\b|\bto ship\b": "freight",
    r"\bbehind schedule\b|\bdelayed\b|\bdelays?\b|\bslow\b|\bslowest\b|\bpunctual\b": "late",
    r"\bratings?\b|\bstars?\b|\bfeedback\b": "review",
    r"\bbuyers?\b|\bshoppers?\b|\bpurchasers?\b": "customers",
    r"\bvendors?\b|\bmerchants?\b|\bsuppliers?\b": "sellers",
    r"\bparcels?\b|\bpackages?\b|\bshipments?\b": "orders",
    r"\bcouriers?\b|\blogistics\b": "carrier",
    r"\brely\b|\breliable\b|\btrustworthy\b|\bfindings\b|\btrust\b": "trust results",
    r"\bforecast\b|\banticipate\b": "predict",
    r"\bwhy\b": "why reason cause",
}
_EXTRA_STOP = {"tell", "please", "show", "give", "know", "want", "need", "like", "us", "me", "our", "we", "you",
               "i", "my", "can", "could", "would", "should", "much", "many", "get", "got", "does", "do", "did"}


def _stem(tok: str) -> str:
    for suf in ("ing", "ed", "es", "s"):
        if len(tok) > len(suf) + 3 and tok.endswith(suf):
            return tok[: -len(suf)]
    return tok


def normalise(text: str) -> str:
    t = text.lower().strip()
    for pat, rep in _SYN.items():
        t = re.sub(pat, rep, t)
    t = re.sub(r"[^a-z0-9%\s-]", " ", t)
    return " ".join(_stem(w) for w in t.split())


@dataclass
class Result:
    kind: str                      # "answer" | "suggest" | "none" | "unavailable"
    entry: dict | None = None
    text: str = ""
    score: float = 0.0
    alternatives: list = field(default_factory=list)   # [(entry_id, title, score)]


class ChatEngine:
    def __init__(self, facts: dict | None = None, catalog: list | None = None):
        self.facts = load_facts() if facts is None else facts
        self.catalog = catalog or CATALOG
        self.by_id = {e["id"]: e for e in self.catalog}
        self._rows = [(e["id"], p) for e in self.catalog for p in [e["title"], *e["questions"]]]
        corpus = [normalise(p) for _, p in self._rows]
        self._stop = set(_stem(w) for w in ENGLISH_STOP_WORDS | _EXTRA_STOP) | ENGLISH_STOP_WORDS | _EXTRA_STOP
        self._word = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words=sorted(self._stop))
        self._char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)
        self._Mw = self._word.fit_transform(corpus)
        self._Mc = self._char.fit_transform(corpus)
        self._ids = [i for i, _ in self._rows]
        self.router = None   # optional: chat/llm_router.make_router(); only ever returns an existing entry id

    # ------------------------------------------------------------ availability
    def is_available(self, entry: dict) -> bool:
        return all(k in self.facts for k in entry.get("requires", []))

    def active_entries(self) -> list:
        return [e for e in self.catalog if self.is_available(e)]

    def missing_facts(self, entry: dict) -> list:
        return [k for k in entry.get("requires", []) if k not in self.facts]

    # ------------------------------------------------------------ scoring
    def _coverage(self, q: str) -> float:
        """Share of the question's meaningful words that the catalog knows. TF-IDF silently ignores
        unknown words, which would let 'sellers slow to hand parcels to the courier' look like a perfect
        match for 'sellers'. Scaling by coverage stops a partial match from passing as a confident one."""
        toks = [w for w in re.findall(r"[a-z0-9%]+", q) if w not in self._stop]
        if not toks:
            return 0.0
        vocab = self._word.vocabulary_
        return sum(w in vocab for w in toks) / len(toks)

    def scores(self, question: str) -> list:
        """[(entry_id, score)] best first, one row per entry (its best-matching phrase)."""
        q = normalise(question)
        sw = (self._word.transform([q]) @ self._Mw.T).toarray()[0]
        sc = (self._char.transform([q]) @ self._Mc.T).toarray()[0]
        s = (0.6 * sw + 0.4 * sc) * self._coverage(q)
        best = {}
        for eid, v in zip(self._ids, s):
            if v > best.get(eid, -1):
                best[eid] = float(v)
        return sorted(best.items(), key=lambda kv: -kv[1])

    # ------------------------------------------------------------ public API
    def ask(self, question: str) -> Result:
        if not question or len(question.strip()) < 3:
            return Result("none", text="Please type a question.")
        ranked = self.scores(question)
        (top_id, top), second = ranked[0], (ranked[1][1] if len(ranked) > 1 else 0.0)
        alts = [(i, self.by_id[i]["title"], s) for i, s in ranked if self.is_available(self.by_id[i])][:3]
        if top >= T_ANSWER and top - second >= MARGIN:
            return self.answer_for(top_id, score=top, alternatives=alts)
        if top >= T_SUGGEST:
            if self.router is not None:   # let a language model PICK among the stored questions (never write)
                choice = self.router(question, [(e["id"], e["title"]) for e in self.active_entries()])
                if choice in self.by_id and self.is_available(self.by_id[choice]):
                    return self.answer_for(choice, score=top, alternatives=alts)
            return Result("suggest", score=top, alternatives=alts,
                          text="I'm not sure which of these you mean. Pick one:")
        return Result("none", score=top, alternatives=[],
                      text="I don't have a verified answer to that on the dashboard pages. "
                           "Here are questions I can answer:")

    def answer_for(self, entry_id: str, score: float = 1.0, alternatives: list | None = None) -> Result:
        e = self.by_id[entry_id]
        if not self.is_available(e):
            return Result("unavailable", entry=e, score=score, alternatives=alternatives or [],
                          text="That answer needs results that haven't been generated yet. Run the analysis "
                               "scripts and `python 04_build_chat_facts.py`, then ask again.")
        try:
            text = e["answer"].format_map(self.facts)
        except (KeyError, ValueError, IndexError):
            return Result("unavailable", entry=e, score=score, text="That answer is temporarily unavailable.")
        return Result("answer", entry=e, text=text, score=score, alternatives=alternatives or [])

    # ------------------------------------------------------------ topic menu (button-driven chat)
    def topic_menu(self) -> list:
        """[(name, icon, blurb, number_of_available_questions)] for topics that have at least one answer."""
        out = []
        for t in TOPICS:
            n = sum(any(tp == t["name"] for tp, _ in e["topics"]) for e in self.active_entries())
            if n:
                out.append((t["name"], t["icon"], t["blurb"], n))
        return out

    def topic_questions(self, topic: str) -> list:
        """[(sub_heading, [(entry_id, title), ...])] for one topic, in catalog order."""
        groups = {}
        for e in self.active_entries():
            for tp, grp in e["topics"]:
                if tp == topic:
                    groups.setdefault(grp, []).append((e["id"], e["title"]))
        return list(groups.items())

    def main_topic(self, entry: dict) -> str:
        return entry["topics"][0][0]

    def suggestions(self, n: int = 6) -> list:
        """Questions to show as chips (first n active entries, in catalog order)."""
        return [(e["id"], e["title"]) for e in self.active_entries()][:n]


def log_unanswered(question: str, score: float, path: Path = UNANSWERED_LOG) -> None:
    """Questions with no match tell you which page to build next."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["time_utc", "question", "best_score"])
            w.writerow([datetime.now(timezone.utc).isoformat(timespec="seconds"), question, f"{score:.2f}"])
    except OSError:
        pass
