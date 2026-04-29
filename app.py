from pathlib import Path
import streamlit as st

from auth.auth import login, signup

st.set_page_config(
    page_title="Smart File Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)


def load_styles() -> None:
    css_path = Path(__file__).parent / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)


def metric_card(title: str, value: str, icon: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="glass-card metric-card animate-rise">
            <div class="metric-top">
                <span class="metric-icon">{icon}</span>
                <span class="metric-title">{title}</span>
            </div>
            <div class="metric-value">{value}</div>
            <div class="metric-subtitle">{subtitle}</div>
        </div>
        """,
        unsafe_allow_html=True
    )


def feature_card(icon: str, title: str, description: str) -> None:
    st.markdown(
        f"""
        <div class="glass-card feature-card animate-rise">
            <div class="feature-icon">{icon}</div>
            <h3>{title}</h3>
            <p>{description}</p>
        </div>
        """,
        unsafe_allow_html=True
    )


def switch_to_chat() -> None:
    try:
        st.switch_page("pages/chat.py")
    except Exception:
        st.info("Open the Chat page from Streamlit's page navigation.")


load_styles()

# Session
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False


if not st.session_state.logged_in:
    st.markdown(
        """
        <div class="auth-hero glass-card">
            <span class="eyebrow">AI Workspace</span>
            <h1>Smart File Assistant</h1>
            <p>
                Securely upload PDFs, run semantic retrieval with FAISS, and chat with grounded AI answers.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    tab1, tab2 = st.tabs(["Login", "Sign Up"])

    with tab1:
        login()

    with tab2:
        signup()

else:
    st.sidebar.markdown(
        """
        <div class="sidebar-brand glass-card">
            <h3>Smart File Assistant</h3>
            <p>AI-powered PDF intelligence</p>
        </div>
        """,
        unsafe_allow_html=True
    )
    st.sidebar.markdown(f'Signed in as **{st.session_state.get("username", "User")}**')

    if st.sidebar.button("Open AI Workspace", use_container_width=True, type="primary"):
        switch_to_chat()

    if st.sidebar.button("Logout", use_container_width=True):
        st.session_state.logged_in = False
        st.rerun()

    all_docs = st.session_state.get("documents", {})
    all_sessions = st.session_state.get("chat_sessions", {})
    query_count = sum(
        1
        for session in all_sessions.values()
        for message in session.get("messages", [])
        if message.get("role") == "user"
    )
    answer_count = sum(
        1
        for session in all_sessions.values()
        for message in session.get("messages", [])
        if message.get("role") == "assistant"
    )

    st.markdown(
        """
        <div class="dashboard-hero glass-card">
            <span class="eyebrow">Document Intelligence</span>
            <h1>Modern AI Workspace For Your PDFs</h1>
            <p>
                Build answers from uploaded documents with retrieval-augmented generation,
                organized chat sessions, and a clean SaaS-grade interface.
            </p>
        </div>
        """,
        unsafe_allow_html=True
    )

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        metric_card("Documents", str(len(all_docs)), "📄", "Library ready")
    with m2:
        metric_card("Conversations", str(len(all_sessions)), "🕘", "Multi-session memory")
    with m3:
        metric_card("Queries", str(query_count), "❓", "User prompts sent")
    with m4:
        metric_card("AI Answers", str(answer_count), "🤖", "Grounded responses")

    st.markdown("### Why this workspace feels better")
    f1, f2, f3 = st.columns(3)
    with f1:
        feature_card(
            "💬",
            "Chat-first UX",
            "A focused workspace inspired by modern AI SaaS tools for faster Q&A flow."
        )
    with f2:
        feature_card(
            "📚",
            "Document-aware sessions",
            "Keep chats tied to uploaded PDFs so each conversation stays contextual."
        )
    with f3:
        feature_card(
            "⚡",
            "RAG performance",
            "FAISS-backed retrieval and OpenAI generation produce relevant answers quickly."
        )

    c1, c2 = st.columns([1, 3])
    with c1:
        if st.button("Launch Workspace", use_container_width=True, type="primary"):
            switch_to_chat()
    with c2:
        st.markdown(
            """
            <div class="cta-hint">
                Tip: Upload documents in the Chat page to unlock full retrieval and session history.
            </div>
            """,
            unsafe_allow_html=True
        )
