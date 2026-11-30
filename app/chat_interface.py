import pandas as pd
import streamlit as st

try:
    from app.agent import GeminiAgent
except ImportError:  # launched from inside app/
    from agent import GeminiAgent

st.title("Cropland Database Agent")
st.caption("All area values are reported in hectares")

with st.expander("Example Questions"):
    st.markdown("""
- Could you show me the total cropland area in the United States in 2024?
- Summarize the top ten countries where satellite-derived cropland estimates are closest to FAOSTAT values.
- Which countries have the largest difference between FTW cropland estimates and FAOSTAT cropland statistics?
- How has the total cropland area in Argentina changed over the last 5 years?
- How has the percentage of cropland compared to other land use types changed over the last 5 years in the United States?
""")

# initialize the agent once per browser session (keeps Gemini chat memory)
if "agent" not in st.session_state:
    try:
        st.session_state.agent = GeminiAgent()
    except RuntimeError as e:
        st.error(str(e))
        st.stop()

# initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []


def render_extras(message):
    """Charts and SQL attached to an assistant message."""
    for chart in message.get("charts", []):
        df = pd.DataFrame(chart["data"]).set_index(chart["x"])[[chart["y"]]]
        st.subheader(chart["title"])
        if chart["chart_type"] == "line":
            st.line_chart(df)
        else:
            st.bar_chart(df)
    if message.get("queries"):
        with st.expander("SQL used"):
            for q in message["queries"]:
                st.code(q, language="sql")


# display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        render_extras(message)

# chat input
if prompt := st.chat_input("Ask about cropland, land use, yield, or the FAOSTAT vs FTW datasets"):
    # display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)
    # add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

    # response
    with st.chat_message("assistant"):
        with st.spinner("Querying the database..."):
            out = st.session_state.agent.ask(prompt)
        assistant_message = {
            "role": "assistant",
            "content": out["text"],
            "charts": out["charts"],
            "queries": out["queries"],
        }
        st.markdown(assistant_message["content"])
        if out["error"]:
            st.caption(f"Details: {out['error']}")
        render_extras(assistant_message)
    st.session_state.messages.append(assistant_message)
