"""Step 4 - 'Ask Insight AI': a guided help-desk style chat for non-technical users.

Flow (buttons first, like a customer-support bot):
    pick a topic  ->  pick a question  ->  read the answer  ->  more questions / back to topics / end chat
There is also a box at the bottom to type a question in your own words.

Every reply is a stored answer from chat/catalog.py with numbers from outputs/chat_facts.json, shown with the
page it came from. The chat cannot write free text, so it cannot hallucinate.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import streamlit as st
import streamlit.components.v1 as components

from chat.engine import ChatEngine, log_unanswered
from chat.facts import FACTS_PATH
from chat.llm_router import make_router
from nav import render_nav

st.set_page_config(page_title="Ask Insight AI", page_icon="💬", layout="wide")
render_nav()

ACCENT = "#2E5BFF"
st.markdown(f"""
<style>
/* option buttons inside the chat look like a support bot's quick replies */
[data-testid="stChatMessage"] [data-testid="stBaseButton-secondary"], [data-testid="stChatMessage"] .stButton button {{
    border: 1.5px solid {ACCENT}; color: {ACCENT}; background: #fff; border-radius: 10px;
    padding: .45rem .9rem; justify-content: flex-start; font-weight: 500;
}}
[data-testid="stChatMessage"] [data-testid="stBaseButton-secondary"]:hover, [data-testid="stChatMessage"] .stButton button:hover {{
    background: {ACCENT}; color: #fff; border-color: {ACCENT};
}}
[data-testid="stChatMessage"] [data-testid="stBaseButton-secondary"] p {{ text-align: left; }}
/* the user's own picks sit on the right, like a chat */
[data-testid="stChatMessage"]:has([aria-label="Chat message from user"]) {{
    flex-direction: row-reverse; text-align: right; background: #EEF2FF; border-radius: 14px;
}}
</style>
""", unsafe_allow_html=True)


@st.cache_resource(show_spinner=False)
def get_engine(facts_mtime: float) -> ChatEngine:
    """Rebuilt automatically when 04_build_chat_facts.py writes a new facts file."""
    eng = ChatEngine()
    eng.router = make_router()   # None unless an API key is configured (optional step 5)
    return eng


engine = get_engine(FACTS_PATH.stat().st_mtime if FACTS_PATH.exists() else 0.0)

st.title("💬 Ask Insight AI")
st.caption("Pick a topic and a question. Every answer is taken from the dashboard pages and shows where it came from.")

if not engine.facts:
    st.warning("The answers haven't been prepared yet. Run `python 04_build_chat_facts.py` "
               "(after the analysis scripts 01-03), then reload this page.")
    st.stop()


# ----------------------------------------------------------------------------- conversation state
def _bot(kind, **kw):
    st.session_state.msgs.append({"role": "bot", "kind": kind, **kw})


def _user(text):
    st.session_state.msgs.append({"role": "user", "text": text})


def start():
    st.session_state.msgs = []
    _bot("menu")


if "msgs" not in st.session_state or not st.session_state.msgs:
    start()


def on_topic(name):
    _user(name)
    _bot("topic", topic=name)


def on_question(eid, title, topic):
    _user(title)
    _bot("answer", res=engine.answer_for(eid), topic=topic, typed=False)


def on_menu():
    _user("Back to topics")
    _bot("menu")


def on_end():
    _user("End chat")
    _bot("end")


def on_typed(question):
    _user(question)
    res = engine.ask(question)
    if res.kind == "answer":
        _bot("answer", res=res, topic=engine.main_topic(res.entry), typed=True)
    else:
        if res.kind == "none":
            log_unanswered(question, res.score)
        _bot(res.kind, res=res)


# ----------------------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("How this works")
    st.write("This chat does not write its own answers. Each question you pick has a stored answer built from the "
             "dashboard pages, with its numbers and where it came from.")
    n_active = len(engine.active_entries())
    st.caption(f"{n_active} of {len(engine.catalog)} answers available.")
    meta = engine.facts.get("_meta", {})
    if meta:
        st.caption(f"Numbers prepared: {meta.get('generated_at', '')[:10]} · {meta.get('scope', '')}")
    st.button("Start a new chat", on_click=start, use_container_width=True, key="side_restart")


# ----------------------------------------------------------------------------- rendering
def show_source(entry):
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


def nav_buttons(i, topic=None):
    """The three standard exits shown under every answer, like a support bot's quick replies."""
    if topic:
        st.button(f"More questions about {topic}", key=f"more_{i}", on_click=on_topic, args=(topic,))
    st.button("Back to topics", key=f"menu_{i}", on_click=on_menu)
    st.button("End chat", key=f"end_{i}", on_click=on_end)


def render_bot(m, i, is_last):
    kind = m["kind"]
    if kind == "menu":
        st.markdown("Hi! I'm **Insight AI**. What would you like to know about?")
        if is_last:
            for name, icon, blurb, n in engine.topic_menu():
                st.button(f"{icon} {name}", key=f"topic_{i}_{name}", on_click=on_topic, args=(name,), help=blurb)
    elif kind == "topic":
        topic = m["topic"]
        blurb = next((b for nm, _, b, _ in engine.topic_menu() if nm == topic), "")
        st.markdown(f"Here is what I can tell you about **{topic}** ({blurb}). Pick a question:")
        if is_last:
            for g, qs in engine.topic_questions(topic):
                st.markdown(f"**{g}**")
                for eid, title in qs:
                    st.button(title, key=f"q_{i}_{eid}", on_click=on_question, args=(eid, title, topic))
            st.button("Back to topics", key=f"menu_{i}", on_click=on_menu)
            st.button("End chat", key=f"end_{i}", on_click=on_end)
    elif kind == "answer":
        res = m["res"]
        if res.kind != "answer":
            st.warning(res.text)
        else:
            if m.get("typed"):
                st.caption(f"Answering: *{res.entry['title']}*")
            st.markdown(res.text.replace("$", "\\$"))
            show_source(res.entry)
        if is_last:
            nav_buttons(i, m.get("topic"))
    elif kind in ("suggest", "none"):
        res = m["res"]
        st.markdown(res.text)
        if is_last:
            if res.alternatives:
                for eid, title, _ in res.alternatives:
                    st.button(title, key=f"alt_{i}_{eid}", on_click=on_question,
                              args=(eid, title, engine.main_topic(engine.by_id[eid])))
            else:
                for name, icon, _, _ in engine.topic_menu():
                    st.button(f"{icon} {name}", key=f"nt_{i}_{name}", on_click=on_topic, args=(name,))
            st.button("End chat", key=f"end_{i}", on_click=on_end)
    elif kind == "end":
        st.markdown("Thanks for chatting! You can open any dashboard page from the menu on the left, "
                    "or start a new chat anytime.")
        if is_last:
            st.button("Start a new chat", key=f"restart_{i}", on_click=start)


msgs = st.session_state.msgs
for i, m in enumerate(msgs):
    if m["role"] == "user":
        with st.chat_message("user", avatar="🙋"):
            st.write(m["text"])
    else:
        with st.chat_message("assistant", avatar="🤖"):
            render_bot(m, i, is_last=(i == len(msgs) - 1))

typed = st.chat_input("Or type your own question...")
if typed:
    on_typed(typed)
    st.rerun()

# keep the newest message in view (newer Streamlit versions already do this; this covers the older ones)
if len(msgs) > 1:
    components.html(
        "<script>const d=window.parent.document;"
        "const m=d.querySelector('[data-testid=\"stAppScrollToBottomContainer\"]')||d.querySelector('[data-testid=\"stMain\"]')"
        "||d.querySelector('section.main');"
        "if(m){m.scrollTo({top:m.scrollHeight,behavior:'smooth'});}</script>", height=0)
