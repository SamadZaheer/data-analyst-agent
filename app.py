import os
import altair as alt
import pandas as pd
import streamlit as st

# API key: comes from .env locally (agent.py loads it), from Streamlit secrets in the cloud.
# Must run BEFORE importing agent, because agent.py creates the Gemini client on import.
if not os.environ.get("GEMINI_API_KEY"):
    try:
        os.environ["GEMINI_API_KEY"] = st.secrets["GEMINI_API_KEY"]
    except Exception:
        pass  # no secrets file (normal locally): agent.py will load .env instead

from agent import ask
from scoring import strip_code

# ---------- Constants ----------

MAX_QUESTIONS_PER_SESSION = 10   # per browser session; protects the shared free quota
MAX_QUESTION_CHARS = 300         # real questions are short; long inputs cost tokens

EXAMPLES = [
    "How many fatal crashes were there in 2024?",
    "How many fatal crashes were there each year from 2015 to 2024?",
    "How many crashes were there in each police region in 2024?",
    "Which day of the week had the most crashes in 2024?",
    "Which car brand is involved in the most crashes?",
]

STATUS_NOTES = {
    "max_steps": "The agent reached its step limit before finishing, so this answer may be incomplete. Try a narrower question.",
    "empty_response": "The model returned an empty reply. Please try asking again.",
}

# ---------- Display helpers ----------


def pick_chart_data(result):
    """Return (df, x, y, kind) if the last result is chartable, else None."""
    usable = [q for q in result.queries
              if q.ok and q.data is not None and not q.data.empty]
    if not usable:
        return None

    df = usable[-1].data
    if df.shape[1] != 2 or not (2 <= len(df) <= 50):
        return None

    x, y = df.columns
    if not pd.api.types.is_numeric_dtype(df[y]):
        return None

    kind = "line" if pd.api.types.is_numeric_dtype(df[x]) else "bar"
    return df.dropna(), x, y, kind


def nice(col):
    """crash_count -> 'Crash count' for axis titles."""
    return col.replace("_", " ").capitalize()


def show_chart(result):
    picked = pick_chart_data(result)
    if picked is None:
        return

    df, x, y, kind = picked
    if kind == "line":
        chart = alt.Chart(df).mark_line(point=True).encode(
            x=alt.X(x, type="ordinal", title=nice(x)),
            y=alt.Y(y, type="quantitative", title=nice(y)),
            tooltip=[x, y],
        )
    else:
        chart = alt.Chart(df).mark_bar().encode(
            x=alt.X(y, type="quantitative", title=nice(y)),
            y=alt.Y(x, type="nominal", sort=None, title=nice(x)),
            tooltip=[x, y],
        )

    st.altair_chart(chart)
    st.caption("Chart drawn from the last query's result. Read any caveats in the answer above.")


def show_details(result):
    """The evidence panel: every query our code actually ran, from the execution log."""
    n = len(result.queries)
    label = f"Show SQL and steps ({n} {'query' if n == 1 else 'queries'})"
    with st.expander(label):
        st.caption(
            f"{result.steps} model requests · "
            f"{result.failed_queries} failed/suspicious queries · "
            f"{result.seconds:.1f} s · status: {result.status}"
        )
        if not result.queries:
            st.write("No SQL was run for this question.")

        for i, q in enumerate(result.queries, start=1):
            if not q.ok:
                icon = "❌"
            elif q.warning:
                icon = "⚠️"
            else:
                icon = "✅"
            st.markdown(f"**{icon} Query {i}** (model step {q.step})")
            st.code(q.sql, language="sql", wrap_lines=True)

            if not q.ok:
                st.error(q.error)
            else:
                if q.warning:
                    st.warning(q.warning)
                if q.data is not None:
                    st.dataframe(q.data, hide_index=True)


def show_assistant(result):
    """Draw one agent answer: prose (or error), status note, chart, evidence panel."""
    answer = strip_code(result.answer or "").strip()

    if result.status == "api_error":
        st.error(answer or "Something went wrong calling the AI model. Please try again later.")
    else:
        st.markdown(answer or "_No answer was returned._")
        if result.status in STATUS_NOTES:
            st.warning(STATUS_NOTES[result.status])
        show_chart(result)

    show_details(result)


# ---------- Page ----------

st.set_page_config(page_title="QLD Road Crash Data Agent", page_icon="🚦")

st.title("Queensland Road Crash Data Agent")
st.caption(
    "Ask a question in plain English. An AI agent reads the database schema, "
    "writes and runs read-only SQL on Queensland road crash data (TMR, "
    "data.qld.gov.au), checks the result, and answers."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

if "questions_asked" not in st.session_state:
    st.session_state.questions_asked = 0

limit_reached = st.session_state.questions_asked >= MAX_QUESTIONS_PER_SESSION

# ---------- Sidebar ----------

picked = None

with st.sidebar:
    st.header("Try an example")
    for ex in EXAMPLES:
        if st.button(ex, disabled=limit_reached):
            picked = ex

    st.header("About the data")
    st.markdown(
        "- **Source:** Queensland road crash data, Department of Transport and Main Roads "
        "([data.qld.gov.au](https://www.data.qld.gov.au)), licensed under CC BY 4.0.\n"
        "- **2025** covers January to June only.\n"
        "- **Property-damage-only** crashes are recorded only up to 2010.\n"
        "- **Fatal crashes are not deaths:** one fatal crash can kill several people.\n"
        "- **Police regions** (e.g. Brisbane) are not council areas (e.g. Brisbane City)."
    )

    st.header("How it works")
    st.markdown(
        "Each question is answered on its own, so follow-ups like *\"and in 2023?\"* "
        "won't work. Ask the full question instead.\n\n"
        "Runs on a free AI tier: answers can take up to a minute, and there's a daily limit."
    )
    st.caption(f"Free demo: up to {MAX_QUESTIONS_PER_SESSION} questions per visit.")

    if st.button("Clear chat"):
        st.session_state.messages = []
        st.rerun()

# ---------- Conversation ----------

# Redraw the conversation so far (the whole script re-runs on every interaction)
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            show_assistant(msg["result"])

typed = st.chat_input(
    "e.g. How many fatal crashes were there in 2024?",
    max_chars=MAX_QUESTION_CHARS,
    disabled=limit_reached,
)
question = None if limit_reached else (typed or picked)

if question:
    st.session_state.questions_asked += 1
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking... (on the free tier this can take up to a minute)"):
            result = ask(question, verbose=False)
        show_assistant(result)

    st.session_state.messages.append({"role": "assistant", "result": result})

if st.session_state.questions_asked >= MAX_QUESTIONS_PER_SESSION:
    st.info(
        f"You've reached the limit of {MAX_QUESTIONS_PER_SESSION} questions for this visit. "
        "This demo runs on a free API tier shared by all visitors, so thanks for understanding!"
    )