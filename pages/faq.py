import streamlit as st

st.title("❓ FAQ")

if "messages" in st.session_state:

    for q in st.session_state.messages:

        if q["role"]=="user":

            with st.expander(q["content"]):

                st.write("Answer available in chat history.")