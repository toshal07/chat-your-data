from __future__ import annotations

import base64
import hashlib
import html
import os
import time
from datetime import datetime
from pathlib import Path

import fitz
import streamlit as st

from rag.rag_pipeline import create_rag

st.set_page_config(
    page_title="AI Document Workspace",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ROOT_DIR = Path(__file__).resolve().parents[1]
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)


def load_styles() -> None:
    css_path = ROOT_DIR / "assets" / "styles.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text()}</style>", unsafe_allow_html=True)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def readable_time(value: str, include_year: bool = False) -> str:
    try:
        dt_value = datetime.fromisoformat(value)
        if include_year:
            return dt_value.strftime("%b %d, %Y • %I:%M %p")
        return dt_value.strftime("%b %d • %I:%M %p")
    except Exception:
        return value or "Now"


def format_size(size_in_bytes: int) -> str:
    if size_in_bytes < 1024:
        return f"{size_in_bytes} B"
    if size_in_bytes < 1024 * 1024:
        return f"{size_in_bytes / 1024:.1f} KB"
    return f"{size_in_bytes / (1024 * 1024):.1f} MB"


def sanitize_message_content(content: str) -> str:
    raw = str(content or "")
    cleaned = (
        raw
        .replace("&lt;/div&gt;", "")
        .replace("&lt;div&gt;", "")
        .replace("</div>", "")
        .replace("<div>", "")
    )

    lines = [
        line
        for line in cleaned.splitlines()
        if line.strip() not in {"</div>", "<div>", "&lt;/div&gt;", "&lt;div&gt;"}
    ]
    normalized = "\n".join(lines).strip()
    return normalized if normalized else raw.strip()


def safe_filename(name: str) -> str:
    cleaned = "".join(c if c.isalnum() or c in {"-", "_", "."} else "_" for c in name)
    if not cleaned.lower().endswith(".pdf"):
        cleaned += ".pdf"
    return cleaned


def generate_pdf_preview(pdf_bytes: bytes) -> str:
    pdf_doc = None
    try:
        pdf_doc = fitz.open(stream=pdf_bytes, filetype="pdf")
        page = pdf_doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(0.65, 0.65), alpha=False)
        preview_bytes = pix.tobytes("png")
        return base64.b64encode(preview_bytes).decode("utf-8")
    except Exception:
        return ""
    finally:
        if pdf_doc is not None:
            pdf_doc.close()


def create_new_session(doc_id: str | None = None) -> str:
    session_id = f"session_{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    stamp = now_iso()
    st.session_state.chat_sessions[session_id] = {
        "id": session_id,
        "title": "New Chat",
        "created_at": stamp,
        "updated_at": stamp,
        "doc_id": doc_id,
        "messages": []
    }
    st.session_state.active_session_id = session_id
    return session_id


def initialize_state() -> None:
    defaults = {
        "documents": {},
        "qa_chains": {},
        "chat_sessions": {},
        "active_doc_id": None,
        "active_session_id": None,
        "show_doc_panel": True,
        "show_history_panel": True,
        "messages": [],
        "qa": None
    }

    for key, default_value in defaults.items():
        if key not in st.session_state:
            if isinstance(default_value, dict):
                st.session_state[key] = {}
            elif isinstance(default_value, list):
                st.session_state[key] = []
            else:
                st.session_state[key] = default_value

    # Migrate legacy single-chat messages into the new session model.
    if st.session_state.messages and not st.session_state.chat_sessions:
        migrated_session = create_new_session(doc_id=st.session_state.active_doc_id)
        for item in st.session_state.messages:
            st.session_state.chat_sessions[migrated_session]["messages"].append(
                {
                    "role": item.get("role", "assistant"),
                    "content": str(item.get("content", "")),
                    "timestamp": datetime.now().strftime("%I:%M %p").lstrip("0")
                }
            )

    if not st.session_state.chat_sessions:
        create_new_session(doc_id=st.session_state.active_doc_id)

    if st.session_state.active_session_id not in st.session_state.chat_sessions:
        first_session = next(iter(st.session_state.chat_sessions), None)
        st.session_state.active_session_id = first_session

    # Clean up any accidental HTML fragments from earlier UI versions.
    for session_data in st.session_state.chat_sessions.values():
        for message in session_data.get("messages", []):
            content = str(message.get("content", ""))
            cleaned = sanitize_message_content(content)
            message["content"] = cleaned if cleaned else content


def active_session() -> dict:
    current_id = st.session_state.active_session_id
    if current_id not in st.session_state.chat_sessions:
        current_id = create_new_session(doc_id=st.session_state.active_doc_id)
    return st.session_state.chat_sessions[current_id]


def push_message(role: str, content: str) -> None:
    session = active_session()
    stamp = datetime.now().strftime("%I:%M %p").lstrip("0")
    clean_content = sanitize_message_content(content)
    if not clean_content:
        clean_content = str(content).strip()

    session["messages"].append({"role": role, "content": clean_content, "timestamp": stamp})
    session["updated_at"] = now_iso()

    if role == "user" and (session.get("title") in {"", "New Chat"}):
        session["title"] = clean_content[:52] + ("..." if len(clean_content) > 52 else "")

    # Keep old key synchronized for backward compatibility.
    st.session_state.messages = session["messages"]


def add_uploaded_document(uploaded_file) -> str | None:
    pdf_bytes = uploaded_file.getvalue()
    if not pdf_bytes:
        return None

    digest = hashlib.sha1(pdf_bytes).hexdigest()[:12]
    doc_id = digest

    if doc_id in st.session_state.documents:
        return doc_id

    clean_name = safe_filename(uploaded_file.name or f"document_{digest}.pdf")
    stored_path = UPLOAD_DIR / f"{digest}_{clean_name}"
    stored_path.write_bytes(pdf_bytes)

    st.session_state.documents[doc_id] = {
        "id": doc_id,
        "name": uploaded_file.name or clean_name,
        "path": str(stored_path),
        "size": len(pdf_bytes),
        "uploaded_at": now_iso(),
        "preview": generate_pdf_preview(pdf_bytes)
    }

    if not st.session_state.active_doc_id:
        st.session_state.active_doc_id = doc_id

    session = active_session()
    if not session.get("doc_id"):
        session["doc_id"] = doc_id

    return doc_id


def delete_document(doc_id: str) -> None:
    doc_data = st.session_state.documents.pop(doc_id, None)
    st.session_state.qa_chains.pop(doc_id, None)

    if doc_data and doc_data.get("path") and os.path.exists(doc_data["path"]):
        try:
            os.remove(doc_data["path"])
        except OSError:
            pass

    for session in st.session_state.chat_sessions.values():
        if session.get("doc_id") == doc_id:
            session["doc_id"] = None

    if st.session_state.active_doc_id == doc_id:
        st.session_state.active_doc_id = next(iter(st.session_state.documents), None)


def get_or_create_chain(doc_id: str):
    if doc_id not in st.session_state.documents:
        raise ValueError("Document not found")

    if doc_id not in st.session_state.qa_chains:
        doc_path = st.session_state.documents[doc_id]["path"]
        st.session_state.qa_chains[doc_id] = create_rag(doc_path)

    st.session_state.qa = st.session_state.qa_chains[doc_id]
    return st.session_state.qa_chains[doc_id]


def ask_document(doc_id: str, question: str) -> str:
    try:
        qa_chain = get_or_create_chain(doc_id)

        try:
            response = qa_chain.run(question)
        except Exception:
            response = qa_chain.invoke({"query": question})

        if isinstance(response, dict):
            for key in ("result", "answer", "output_text"):
                if key in response and response[key]:
                    return str(response[key])
            return str(response)

        answer = str(response)
        if answer.strip():
            return answer

        return "I could not find a confident answer in the selected document."
    except Exception as exc:
        return f"I ran into an issue while searching this document: {exc}"


def chat_message(role: str, content: str, timestamp: str = "", typing: bool = False) -> str:
    role_class = "user" if role == "user" else "assistant"
    label = "You" if role_class == "user" else "AI Assistant"
    avatar = "🧑" if role_class == "user" else "🤖"
    safe_content = html.escape(sanitize_message_content(content)).replace("\n", "<br>")
    safe_timestamp = html.escape(timestamp)

    typing_html = ""
    if typing:
        typing_html = """
            <div class="typing-indicator" aria-label="AI typing">
                <span></span><span></span><span></span>
            </div>
        """

    return f"""
        <div class="chat-row {role_class}">
            <div class="chat-avatar">{avatar}</div>
            <div class="chat-bubble {role_class}">
                <div class="chat-meta">{label}{" • " + safe_timestamp if safe_timestamp else ""}</div>
                <div class="chat-content">{safe_content}</div>
                {typing_html}
            </div>
        </div>
    """


def document_card(doc_id: str, doc: dict, is_active: bool) -> str:
    active_class = "active" if is_active else ""
    preview_block = ""
    if doc.get("preview"):
        preview_block = f"<img src='data:image/png;base64,{doc['preview']}' alt='PDF preview' class='document-preview' />"
    else:
        preview_block = "<div class='document-preview-placeholder'>Preview unavailable</div>"

    return f"""
        <div class="glass-card document-card {active_class}">
            <div class="document-header">
                <div class="document-icon">📄</div>
                <div>
                    <div class="document-name">{html.escape(doc.get('name', 'Untitled PDF'))}</div>
                    <div class="document-meta">{format_size(doc.get('size', 0))} • {readable_time(doc.get('uploaded_at', ''), include_year=True)}</div>
                </div>
            </div>
            {preview_block}
        </div>
    """


def session_card(session_id: str, session: dict, is_active: bool, doc_name: str) -> str:
    active_class = "active" if is_active else ""
    last_message = session.get("messages", [])[-1]["content"] if session.get("messages") else "No messages yet"
    if len(last_message) > 68:
        last_message = last_message[:68] + "..."

    return f"""
        <div class="glass-card session-card {active_class}">
            <div class="session-head">
                <h4>{html.escape(session.get('title', 'New Chat'))}</h4>
                <span>{readable_time(session.get('updated_at', ''), include_year=False)}</span>
            </div>
            <div class="session-doc">📄 {html.escape(doc_name)}</div>
            <div class="session-preview">{html.escape(last_message)}</div>
        </div>
    """


def metric_card(label: str, value: str, icon: str) -> str:
    return f"""
        <div class="glass-card mini-metric">
            <span>{icon}</span>
            <div>
                <small>{html.escape(label)}</small>
                <strong>{html.escape(value)}</strong>
            </div>
        </div>
    """


def suggested_questions(active_doc_name: str | None) -> list[str]:
    doc_title = active_doc_name or "the document"
    return [
        f"Give me a quick executive summary of {doc_title}.",
        "What are the most important facts or numbers in this PDF?",
        "List key risks, concerns, or limitations mentioned.",
        "Create a concise FAQ from this document."
    ]


load_styles()

if not st.session_state.get("logged_in"):
    st.warning("Please log in from the home page to access the AI workspace.")
    if st.button("Back to Home", use_container_width=True):
        try:
            st.switch_page("app.py")
        except Exception:
            pass
    st.stop()

initialize_state()

left_toggle_col, title_col, right_toggle_col = st.columns([1.2, 4.2, 1.2])
with left_toggle_col:
    left_label = "Hide Library" if st.session_state.show_doc_panel else "Show Library"
    if st.button(left_label, use_container_width=True, key="toggle_left_panel"):
        st.session_state.show_doc_panel = not st.session_state.show_doc_panel
        st.rerun()

with title_col:
    st.markdown(
        """
        <div class="glass-card workspace-banner animate-rise">
            <span class="eyebrow">AI Document Workspace</span>
            <h2>Chat with your PDFs in a focused 3-panel SaaS layout</h2>
            <p>Upload, ask, review sessions, and continue context-rich conversations.</p>
        </div>
        """,
        unsafe_allow_html=True
    )

with right_toggle_col:
    right_label = "Hide History" if st.session_state.show_history_panel else "Show History"
    if st.button(right_label, use_container_width=True, key="toggle_right_panel"):
        st.session_state.show_history_panel = not st.session_state.show_history_panel
        st.rerun()

show_left = st.session_state.show_doc_panel
show_right = st.session_state.show_history_panel

if show_left and show_right:
    widths = [1.2, 2.8, 1.2]
elif show_left and not show_right:
    widths = [1.3, 3.7, 0.01]
elif not show_left and show_right:
    widths = [0.01, 3.7, 1.3]
else:
    widths = [0.01, 1, 0.01]

left_panel, center_panel, right_panel = st.columns(widths, gap="large")

if show_left:
    with left_panel:
        st.markdown("### 📚 Document Library")
        st.caption("Drag and drop PDFs, switch active documents, and preview pages.")

        uploaded_files = st.file_uploader(
            "Drop PDF files here",
            type=["pdf"],
            accept_multiple_files=True,
            key="pdf_library_uploader",
            help="You can upload multiple PDF files."
        )

        if uploaded_files:
            for uploaded_file in uploaded_files:
                add_uploaded_document(uploaded_file)

        docs = st.session_state.documents
        active_doc_id = st.session_state.active_doc_id

        if docs:
            doc_ids = list(docs.keys())
            if active_doc_id not in docs:
                active_doc_id = doc_ids[0]
                st.session_state.active_doc_id = active_doc_id

            selector_index = doc_ids.index(st.session_state.active_doc_id)
            selected_doc_id = st.selectbox(
                "Active document",
                options=doc_ids,
                index=selector_index,
                format_func=lambda option: docs[option]["name"],
                key="active_document_selector"
            )
            st.session_state.active_doc_id = selected_doc_id

            active_doc = docs[selected_doc_id]
            st.markdown("#### Preview")
            if active_doc.get("preview"):
                st.image(base64.b64decode(active_doc["preview"]), use_container_width=True)
            else:
                st.info("No preview available for this file.")

            st.markdown("#### Uploaded PDFs")
            for doc_id, doc_data in list(docs.items()):
                st.markdown(
                    document_card(doc_id, doc_data, doc_id == st.session_state.active_doc_id),
                    unsafe_allow_html=True
                )
                use_col, delete_col = st.columns(2)
                with use_col:
                    if st.button("Use", key=f"use_doc_{doc_id}", use_container_width=True):
                        st.session_state.active_doc_id = doc_id
                        active_session()["doc_id"] = doc_id
                        st.rerun()
                with delete_col:
                    if st.button("Delete", key=f"delete_doc_{doc_id}", use_container_width=True):
                        delete_document(doc_id)
                        st.rerun()
        else:
            st.markdown(
                """
                <div class="glass-card empty-state">
                    <h4>No documents yet</h4>
                    <p>Upload your first PDF to start an AI conversation.</p>
                </div>
                """,
                unsafe_allow_html=True
            )

with center_panel:
    current_session = active_session()
    docs = st.session_state.documents
    active_doc_id = st.session_state.active_doc_id
    active_doc_name = docs.get(active_doc_id, {}).get("name", "No document selected")

    st.markdown(
        f"""
        <div class="glass-card chat-header animate-rise">
            <div>
                <span class="eyebrow">AI Chat Workspace</span>
                <h3>{html.escape(current_session.get('title', 'New Chat'))}</h3>
                <p>Active document: {html.escape(active_doc_name)}</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )

    k1, k2, k3 = st.columns(3)
    with k1:
        st.markdown(metric_card("Messages", str(len(current_session.get("messages", []))), "💬"), unsafe_allow_html=True)
    with k2:
        st.markdown(metric_card("Sessions", str(len(st.session_state.chat_sessions)), "🕒"), unsafe_allow_html=True)
    with k3:
        st.markdown(metric_card("Documents", str(len(st.session_state.documents)), "📄"), unsafe_allow_html=True)

    pending_prompt = ""

    if not current_session.get("messages"):
        st.markdown("#### Suggested questions")
        suggestion_list = suggested_questions(active_doc_name if active_doc_id else None)
        s1, s2 = st.columns(2)
        for idx, suggestion in enumerate(suggestion_list):
            target_col = s1 if idx % 2 == 0 else s2
            with target_col:
                if st.button(suggestion, key=f"suggested_q_{idx}", use_container_width=True):
                    pending_prompt = suggestion

    st.markdown("#### Conversation")
    if current_session.get("messages"):
        for message in current_session["messages"]:
            st.markdown(
                chat_message(
                    role=message.get("role", "assistant"),
                    content=message.get("content", ""),
                    timestamp=message.get("timestamp", "")
                ),
                unsafe_allow_html=True
            )
    else:
        st.markdown(
            """
            <div class="glass-card empty-state">
                <h4>Start asking questions</h4>
                <p>Your messages will appear here in a ChatGPT-style timeline.</p>
            </div>
            """,
            unsafe_allow_html=True
        )

    user_prompt = ""
    with st.form("chat_prompt_form", clear_on_submit=True):
        input_col, send_col = st.columns([6, 1])
        with input_col:
            user_prompt = st.text_input(
                "Ask your document",
                placeholder="Ask anything about the active PDF...",
                label_visibility="collapsed"
            )
        with send_col:
            send_clicked = st.form_submit_button("Send", use_container_width=True)

    prompt_to_process = pending_prompt or (user_prompt.strip() if send_clicked else "")

    if prompt_to_process:
        if not st.session_state.active_doc_id:
            st.warning("Please upload and select a PDF before asking questions.")
        else:
            current_session["doc_id"] = st.session_state.active_doc_id
            push_message("user", prompt_to_process)

            with st.spinner("Searching your document and drafting an answer..."):
                answer = ask_document(st.session_state.active_doc_id, prompt_to_process)

            answer = answer.strip() or "I could not generate a response for that question."
            answer_stamp = datetime.now().strftime("%I:%M %p").lstrip("0")
            typing_placeholder = st.empty()
            animated_text = ""

            for token in answer.split():
                animated_text = f"{animated_text}{token} "
                typing_placeholder.markdown(
                    chat_message("assistant", animated_text.strip(), answer_stamp, typing=True),
                    unsafe_allow_html=True
                )
                time.sleep(0.015)

            typing_placeholder.empty()
            push_message("assistant", answer)
            st.rerun()

if show_right:
    with right_panel:
        st.markdown("### 🕘 Chat Sessions")
        st.caption("Open previous conversations or start a new one.")

        if st.button("＋ New Chat", key="new_chat_button", use_container_width=True, type="primary"):
            create_new_session(doc_id=st.session_state.active_doc_id)
            st.rerun()

        sessions = st.session_state.chat_sessions

        if sessions:
            ordered_sessions = sorted(
                sessions.items(),
                key=lambda item: item[1].get("updated_at", ""),
                reverse=True
            )

            for session_id, session_data in ordered_sessions:
                doc_name = st.session_state.documents.get(session_data.get("doc_id"), {}).get("name", "No document")

                st.markdown(
                    session_card(
                        session_id=session_id,
                        session=session_data,
                        is_active=(session_id == st.session_state.active_session_id),
                        doc_name=doc_name
                    ),
                    unsafe_allow_html=True
                )

                if st.button("Open", key=f"open_session_{session_id}", use_container_width=True):
                    st.session_state.active_session_id = session_id
                    linked_doc = session_data.get("doc_id")
                    if linked_doc in st.session_state.documents:
                        st.session_state.active_doc_id = linked_doc
                    st.rerun()
        else:
            st.markdown(
                """
                <div class="glass-card empty-state">
                    <h4>No chat history yet</h4>
                    <p>Start your first conversation to see session history here.</p>
                </div>
                """,
                unsafe_allow_html=True
            )
