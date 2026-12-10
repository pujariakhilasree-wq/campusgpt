"""Dark workspace look for the Streamlit app (CSS and small HTML helpers)."""

import html

import streamlit as st

CSS = """
<style>
.block-container { max-width: 900px; padding-top: 1.2rem; }
[data-testid="stSidebar"] { border-right: 1px solid #334155; }

.topbar {
    display: flex; align-items: center; justify-content: space-between;
    padding: 0.4rem 0 1rem; border-bottom: 1px solid #334155; margin-bottom: 1.4rem;
}
.brand { font-size: 1.2rem; font-weight: 700; color: #F8FAFC; }
.brand span { color: #F59E0B; }
.pill {
    font-size: 0.75rem; color: #94A3B8; border: 1px solid #334155;
    border-radius: 999px; padding: 0.15rem 0.75rem;
}

.hero-title {
    font-size: 2rem; font-weight: 700; color: #F8FAFC;
    text-align: center; margin-top: 1.4rem;
}
.hero-sub { text-align: center; color: #94A3B8; margin: 0.3rem 0 1.6rem; }

.stButton button {
    background: #1E293B; border: 1px solid #334155; border-radius: 12px;
    color: #E2E8F0; transition: all 0.15s ease;
}
.stButton button:hover {
    border-color: #F59E0B; color: #FBBF24; background: #243247;
}

[data-testid="stChatMessage"] {
    background: #1E293B; border: 1px solid #334155;
    border-radius: 16px; padding: 1rem 1.1rem;
}
[data-testid="stChatInput"] { border-radius: 16px; }

.src-card {
    background: #0F172A; border: 1px solid #334155; border-radius: 12px;
    padding: 0.6rem 0.8rem; margin-top: 0.6rem;
}
.src-head {
    display: flex; align-items: center; justify-content: space-between;
    font-size: 0.85rem; color: #CBD5E1; margin-bottom: 0.3rem;
}
.src-badge {
    background: #3A2A07; color: #FBBF24; border-radius: 999px;
    padding: 0.05rem 0.6rem; font-size: 0.75rem;
}
.src-text { font-size: 0.8rem; color: #94A3B8; line-height: 1.45; }

.stButton button {
    height: auto;
    min-height: 3rem;
    text-align: left;
    justify-content: flex-start;
}
.stButton button p,
.stButton button div[data-testid="stMarkdownContainer"] p {
    white-space: normal;
    overflow: visible;
    text-overflow: clip;
}
</style>
"""

TOPBAR_HTML = (
    '<div class="topbar">'
    '<div class="brand">🎓 Campus<span>GPT</span></div>'
    '<div class="pill">Public demo</div>'
    "</div>"
)


def source_card_html(source: str, page: int, text: str) -> str:
    """A small card showing where an answer came from (used in Stage 2)."""
    excerpt = text if len(text) <= 220 else text[:220].rsplit(" ", 1)[0] + "..."
    return (
        '<div class="src-card">'
        f'<div class="src-head"><span>📄 {html.escape(source)}</span>'
        f'<span class="src-badge">Page {int(page)}</span></div>'
        f'<div class="src-text">{html.escape(excerpt)}</div>'
        "</div>"
    )


def inject_css() -> None:
    """Apply the custom styles to the page."""
    st.markdown(CSS, unsafe_allow_html=True)