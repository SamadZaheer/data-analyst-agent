import streamlit as st
from scoring import strip_code
from agent import ask
import altair as alt
import pandas as pd

st.set_page_config(page_title="QLD Road Crash Data Agent", page_icon="🚦")

st.title("Queensland Road Crash Data Agent")
st.caption(
    "Ask a question in plain English. An AI agent reads the database schema, "
    "writes and runs read-only SQL on Queensland road crash data (TMR, "
    "data.qld.gov.au), checks the result, and answers."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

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
    """Draw one agent answer: prose first, then the evidence panel."""
    answer = strip_code(result.answer or "").strip()
    st.markdown(answer or "_No answer was returned._")
    show_chart(result)
    show_details(result)


# Redraw the conversation so far (remember: the whole script re-runs every time)
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        if msg["role"] == "user":
            st.markdown(msg["content"])
        else:
            show_assistant(msg["result"])

question = st.chat_input("e.g. How many fatal crashes were there in 2024?")

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        with st.spinner("Thinking... (on the free tier this can take up to a minute)"):
            result = ask(question, verbose=False)
        show_assistant(result)

    st.session_state.messages.append({"role": "assistant", "result": result})            
