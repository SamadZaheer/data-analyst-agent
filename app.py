import streamlit as st

from agent import ask

st.set_page_config(page_title="QLD Road Crash Data Agent", page_icon="🚦")

st.title("Queensland Road Crash Data Agent")
st.caption(
    "Ask a question in plain English. An AI agent reads the database schema, "
    "writes and runs read-only SQL on Queensland road crash data (TMR, "
    "data.qld.gov.au), checks the result, and answers."
)

if "messages" not in st.session_state:
    st.session_state.messages = []


def show_assistant(result):
    """Draw one agent answer. Used for new answers and for redrawing old ones."""
    st.markdown(result.answer or "_No answer was returned._")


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
