import streamlit as st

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

# initialize chat history
if "messages" not in st.session_state:
    st.session_state.messages = []

# display chat messages from history on app rerun
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# chat input
if prompt := st.chat_input("Ask about cropland, land use, yield, or the FAOSTAT vs FTW datasets"):
    # display user message in chat message container
    with st.chat_message("user"):
        st.markdown(prompt)
    # add user message to chat history
    st.session_state.messages.append({"role": "user", "content": prompt})

# response
