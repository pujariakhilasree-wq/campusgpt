"""CampusGPT - Streamlit app (Stage 10: chat + document question answering)."""

import uuid

import streamlit as st

from src import config, database, documents, llm, rag

st.set_page_config(page_title="CampusGPT", page_icon="🎓", layout="wide")

SUGGESTED_QUESTIONS = [
    "How do I prepare for a campus placement drive?",
    "Explain the difference between a list and a tuple in Python.",
    "What are common HR interview questions and how should I answer them?",
    "How can I improve my attendance percentage if it is low?",
]

NOT_FOUND_MESSAGE = (
    "I could not find this in the uploaded documents. "
    "Try rephrasing your question, upload a more relevant document, "
    "or turn off 'Answer from my documents' for general help."
)

database.init_db()

DEFAULTS = {
    "conversation_id": None,
    "pending_question": None,
    "doc_chunks": [],
    "doc_files": [],
    "doc_index": None,
    "uploader_key": 0,
}
for name, value in DEFAULTS.items():
    if name not in st.session_state:
        st.session_state[name] = value

if "owner_id" not in st.session_state:
    st.session_state.owner_id = uuid.uuid4().hex if config.PUBLIC_MODE else "local"


# ---------- Button actions (run before the page redraws) ----------
def start_new_chat() -> None:
    st.session_state.conversation_id = None


def open_conversation(conversation_id: int) -> None:
    st.session_state.conversation_id = conversation_id


def clear_current_chat() -> None:
    database.clear_messages(st.session_state.conversation_id)


def delete_current_chat() -> None:
    database.delete_conversation(st.session_state.conversation_id)
    st.session_state.conversation_id = None


def pick_suggestion(question: str) -> None:
    st.session_state.pending_question = question


def remove_all_documents() -> None:
    st.session_state.doc_chunks = []
    st.session_state.doc_files = []
    st.session_state.doc_index = None
    st.session_state.uploader_key += 1  # resets the upload widget


# ---------- Document handling ----------
def process_uploads(uploaded_files) -> None:
    """Read newly uploaded files, chunk them, and rebuild the search index."""
    added = False
    for file in uploaded_files:
        file_id = f"{file.name}-{file.size}"
        if file_id in st.session_state.doc_files:
            continue
        try:
            pages = documents.extract_pages(file.getvalue(), file.name)
            chunks = documents.chunk_pages(pages)
        except documents.DocumentError as exc:
            st.sidebar.error(f"{file.name}: {exc}")
            continue
        except Exception:
            st.sidebar.error(f"{file.name}: could not be processed.")
            continue
        st.session_state.doc_chunks.extend(chunks)
        st.session_state.doc_files.append(file_id)
        added = True
    if added:
        st.session_state.doc_index = rag.build_index(st.session_state.doc_chunks)


# ---------- Sidebar ----------
def render_sidebar() -> None:
    with st.sidebar:
        st.title("🎓 CampusGPT")
        st.caption("Your AI-powered smart campus assistant")
        st.button("➕ New chat", on_click=start_new_chat, key="new_chat")

        if not config.has_api_key():
            st.warning(
                "AI answers are off: no API key found. Document search still works. "
                "Add ANTHROPIC_API_KEY to your .env file to turn AI answers on."
            )

        st.divider()
        st.subheader("📄 Documents")
        uploaded = st.file_uploader(
            "Upload PDF or TXT files",
            type=["pdf", "txt"],
            accept_multiple_files=True,
            key=f"uploader_{st.session_state.uploader_key}",
        )
        if uploaded:
            with st.spinner("Reading documents..."):
                process_uploads(uploaded)

        if st.session_state.doc_index is not None:
            st.caption(
                f"{len(st.session_state.doc_files)} file(s) loaded, "
                f"{len(st.session_state.doc_chunks)} searchable passages."
            )
            st.toggle("Answer from my documents", value=True, key="use_docs")
            st.button("Remove all documents", on_click=remove_all_documents, key="remove_docs")

        st.divider()
        st.subheader("Chat history")
        conversations = database.list_conversations(st.session_state.owner_id)
        if not conversations:
            st.caption("No saved chats yet.")
        for conv in conversations[:30]:
            is_active = conv["id"] == st.session_state.conversation_id
            label = ("▶ " if is_active else "") + conv["title"]
            st.button(
                label,
                key=f"conv_{conv['id']}",
                on_click=open_conversation,
                args=(conv["id"],),
            )

        if st.session_state.conversation_id is not None:
            st.divider()
            st.button("🧹 Clear this chat", on_click=clear_current_chat, key="clear")
            st.button("🗑️ Delete this chat", on_click=delete_current_chat, key="delete")


# ---------- Answering ----------
def passages_as_text(results: list[dict]) -> str:
    """Show retrieved passages as the answer when AI answers are off."""
    lines = ["AI answers are off, but these are the most relevant passages I found:"]
    for result in results:
        excerpt = result["text"]
        if len(excerpt) > 400:
            excerpt = excerpt[:400].rsplit(" ", 1)[0] + "..."
        lines.append(f"**{result['source']}, page {result['page']}**\n\n> {excerpt}")
    return "\n\n".join(lines)


def get_answer(prompt: str, history: list[dict]) -> tuple[str, str] | None:
    """Return (answer, sources). Return None if an error was shown."""
    index = st.session_state.doc_index
    use_docs = st.session_state.get("use_docs", True) and index is not None

    if use_docs:
        results = index.search(prompt)
        if not results:
            st.markdown(NOT_FOUND_MESSAGE)
            return NOT_FOUND_MESSAGE, ""
        sources = rag.format_sources(results)
        if not config.has_api_key():
            answer = passages_as_text(results)
            st.markdown(answer)
            return answer, sources
        chunks = results
    else:
        chunks, sources = None, ""

    try:
        with st.spinner("Thinking..."):
            answer = st.write_stream(llm.stream_answer(history, prompt, chunks))
    except llm.LLMError as exc:
        st.error(str(exc))
        return None
    except Exception:
        st.error("Something went wrong. Please try again in a moment.")
        return None

    if not answer or not answer.strip():
        st.error("The assistant returned an empty answer. Please try again.")
        return None
    if sources:
        st.caption(f"Sources: {sources}")
    return answer, sources


def handle_prompt(prompt: str, history: list[dict]) -> None:
    """Show the question, get an answer, then save both."""
    prompt = prompt.strip()
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        outcome = get_answer(prompt, history)
    if outcome is None:
        return

    answer, sources = outcome
    if st.session_state.conversation_id is None:
        st.session_state.conversation_id = database.create_conversation(
            prompt[:50], st.session_state.owner_id
        )
    conversation_id = st.session_state.conversation_id
    database.add_message(conversation_id, "user", prompt)
    database.add_message(conversation_id, "assistant", answer, sources)
    st.rerun()  # refresh so the sidebar shows the new chat


# ---------- Chat area ----------
def show_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        if message.get("sources"):
            st.caption(f"Sources: {message['sources']}")
def render_landing() -> None:
    """Welcome screen shown before the first message."""
    st.markdown("## 🎓 Welcome to CampusGPT")
    st.write(
        "Your AI-powered smart campus assistant. Ask about academics, placements "
        "and interviews, or upload your college documents and get answers with "
        "page references."
    )

    features = [
        ("📄", "Ask your documents", "Upload PDF or TXT files. Answers come with file and page references."),
        ("💼", "Placement help", "Practise interview questions and get career guidance."),
        ("🧠", "Learn simply", "Technical concepts explained in plain language with examples."),
    ]
    for column, (icon, title, text) in zip(st.columns(3), features):
        with column:
            with st.container(border=True):
                st.markdown(f"**{icon} {title}**")
                st.caption(text)

    st.markdown("**Try asking:**")
    for index, question in enumerate(SUGGESTED_QUESTIONS):
        st.button(
            question,
            key=f"suggestion_{index}",
            on_click=pick_suggestion,
            args=(question,),
        )
def render_chat() -> None:
    

    conversation_id = st.session_state.conversation_id
    messages = database.get_messages(conversation_id) if conversation_id else []

    prompt = st.chat_input(
        "Ask about academics, placements, interviews, or your documents...",
        max_chars=config.MAX_MESSAGE_CHARS,
    )
    if st.session_state.pending_question:
        prompt = st.session_state.pending_question
        st.session_state.pending_question = None

    if not messages and not prompt:
        render_landing()
    
    for message in messages:
        show_message(message)

    if prompt:
        handle_prompt(prompt, messages)


render_sidebar()
render_chat()