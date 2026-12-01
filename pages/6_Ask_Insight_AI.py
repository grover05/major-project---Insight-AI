"""Step 4 - 'Ask Insight AI': a chat for non-technical users.

Every reply is a stored answer from chat/catalog.py with numbers from outputs/chat_facts.json, shown
together with the page it comes from. The chat cannot write free text, so it cannot hallucinate.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st

from chat.engine import ChatEngine, log_unanswered
from chat.facts import FACTS_PATH
from chat.llm_router import make_router

st.set_page_config(page_title="Ask Insight AI", page_icon="💬", layout="wide")


@st.cache_resource(show_spinner=False)
def get_engine(facts_mtime: float) -> ChatEngine:
    """Rebuilt automatically when 04_build_chat_facts.py writes a new facts file."""
    eng = ChatEngine()
    eng.router = make_router()   # None unless an API key is configured (optional step 5)
    return eng


engine = get_engine(FACTS_PATH.stat().st_mtime if FACTS_PATH.exists() else 0.0)

st.title("Ask Insight AI")
st.caption("Plain-language questions about deliveries, reviews, customers, freight and sellers. "
           "Every answer is taken from the dashboard pages and shows where it came from.")

if not engine.facts:
    st.warning("The answers haven't been prepared yet. Run `python 04_build_chat_facts.py` "
               "(after the analysis scripts 01-03), then reload this page.")
    st.stop()

st.session_state.setdefault("history", [])


# ----------------------------------------------------------------------------- actions
def ask(question: str):
    res = engine.ask(question)
    if res.kind == "none":
        log_unanswered(question, res.score)
    st.session_state.history.append({"q": question, "res": res})


def pick(entry_id: str, title: str):
    st.session_state.history.append({"q": title, "res": engine.answer_for(entry_id)})


def clear():
    st.session_state.history = []


# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("How this works")
    st.write("This chat does not write its own answers. It matches your question to a question the "
             "dashboard already answers and shows that answer with its numbers. If there is no good "
             "match it says so instead of guessing.")
    active = engine.active_entries()
    st.caption(f"{len(active)} of {len(engine.catalog)} answers available.")
    meta = engine.facts.get("_meta", {})
    if meta:
        st.caption(f"Numbers prepared: {meta.get('generated_at', '')[:10]} · {meta.get('scope', '')}")
    st.button("Clear conversation", on_click=clear, use_container_width=True)
    with st.expander("Everything I can answer"):
        by_page = {}
        for e in active:
            by_page.setdefault(e["page"], []).append(e)
        for page, entries in by_page.items():
            st.markdown(f"**{page}**")
            for e in entries:
                st.button(e["title"], key=f"all_{e['id']}", on_click=pick, args=(e["id"], e["title"]),
                          use_container_width=True)


# ----------------------------------------------------------------------------- rendering
def show_source(entry: dict):
    st.caption(f"Source: **{entry['page']}** page · {entry['section']}")
    st.caption(entry["scope"])
    if entry.get("caveat"):
        st.caption(f"Caveat: {entry['caveat']}")
    img = ROOT / entry["image"] if entry.get("image") else None
    if img and img.exists():
        st.image(str(img))
    if entry.get("page_file") and (ROOT / entry["page_file"]).exists():
        try:
            st.page_link(entry["page_file"], label=f"Open the {entry['page']} page", icon="➡️")
        except Exception:
            pass


def show_choices(res, turn: int):
    for eid, title, _ in res.alternatives:
        st.button(title, key=f"alt_{turn}_{eid}", on_click=pick, args=(eid, title))


def show_result(res, turn: int):
    if res.kind == "answer":
        st.caption(f"Answering: *{res.entry['title']}*")
        st.markdown(res.text.replace("$", "\\$"))
        show_source(res.entry)
        others = [a for a in res.alternatives if a[0] != res.entry["id"]][:2]
        if others:
            st.caption("Related questions:")
            for eid, title, _ in others:
                st.button(title, key=f"rel_{turn}_{eid}", on_click=pick, args=(eid, title))
    elif res.kind == "unavailable":
        st.warning(res.text)
    else:  # "suggest" or "none"
        st.markdown(res.text)
        if res.alternatives:
            show_choices(res, turn)
        else:
            for eid, title in engine.suggestions(4):
                st.button(title, key=f"sug_{turn}_{eid}", on_click=pick, args=(eid, title))


# ----------------------------------------------------------------------------- page body
question = st.chat_input("Ask a question, e.g. why are deliveries late?")
if question:
    ask(question)

if not st.session_state.history:
    st.subheader("Try one of these")
    chips = engine.suggestions(6)
    cols = st.columns(2)
    for n, (eid, title) in enumerate(chips):
        cols[n % 2].button(title, key=f"chip_{eid}", on_click=pick, args=(eid, title), use_container_width=True)

for turn, item in enumerate(st.session_state.history):
    with st.chat_message("user"):
        st.write(item["q"])
    with st.chat_message("assistant"):
        show_result(item["res"], turn)
