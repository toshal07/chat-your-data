import streamlit as st

st.title("⚙️ Settings")

username=st.text_input("Update Username")

dark=st.toggle("Dark Mode")

if st.button("Save"):
    st.success("Settings updated")