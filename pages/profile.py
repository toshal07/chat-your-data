import streamlit as st

st.title("👤 Profile Dashboard")

queries=len(st.session_state.get("messages",[]))//2

col1,col2,col3=st.columns(3)

col1.metric("Total Queries",queries)
col2.metric("Documents",len(st.session_state.get("docs",[])))
col3.metric("AI Responses",queries)