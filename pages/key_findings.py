import streamlit as st

st.title("🔎 Key Findings")

if "messages" in st.session_state:

    findings=set()

    for msg in st.session_state.messages:

        if msg["role"]=="assistant":

            findings.add(msg["content"][:150])

    for f in findings:

        st.markdown(
            f"""
            <div class="card">
            {f}
            </div>
            """,
            unsafe_allow_html=True
        )