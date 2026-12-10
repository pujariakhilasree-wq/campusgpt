# 🎓 CampusGPT: AI-Powered Smart Campus Assistant

CampusGPT is a chatbot for college students. It answers questions about academics, placements and interview preparation, and it can answer questions from uploaded college documents (PDF and TXT) with file and page references. When the answer is not in the documents, it says so instead of guessing.

**Live demo:** https://campusgpt-akhilasree.streamlit.app

> The public demo runs with AI answers switched off (no paid API key), so it demonstrates document search with page-referenced sources. Chat history on the free host is temporary and may reset when the app restarts.

## Features

- **Chat interface** built with Streamlit: sidebar, chat history, suggested questions, loading indicators and clear/delete chat options
- **Document Q&A (RAG)**: upload PDF or TXT files, and answers are based on the most relevant passages with `file (page N)` sources
- **Honest answers**: if nothing relevant is found, the app says "I could not find this in the uploaded documents"
- **Conversation memory**: chats are stored in SQLite and can be reopened later
- **Claude-powered answers** with streaming responses (requires an Anthropic API key)
- **Works without an API key**: document search still runs and shows the matching passages
- **Security**: API key kept in an environment file, upload validation (type, size, real PDF check, safe file names), and protection against prompt injection from document text

## Architecture

```mermaid
flowchart TD
    U[Student] --> UI[Streamlit UI: app.py]
    UI --> DB[(SQLite: chat history)]
    UI --> DOC[documents.py: read and chunk PDF/TXT]
    DOC --> IDX[rag.py: TF-IDF search index]
    UI --> IDX
    IDX -->|top matching chunks with source and page| LLM[llm.py: Claude API]
    UI -->|question and chat history| LLM
    LLM -->|streamed answer| UI
```

**How a document question works:** upload, extract text per page, split into overlapping chunks, build a TF-IDF index, retrieve the best chunks for the question, send only those chunks to Claude with strict instructions to answer from them alone, then show the answer with its sources.

## Tech Stack

| Area | Technology |
|---|---|
| Language | Python 3.13 |
| Frontend | Streamlit |
| AI model | Anthropic Claude API |
| Retrieval | scikit-learn (TF-IDF, cosine similarity) |
| PDF reading | pypdf |
| Database | SQLite |
| Testing | pytest |

## Project Structure

```
campusgpt/
├── app.py              # Streamlit interface
├── src/
│   ├── config.py       # settings and API key loading
│   ├── database.py     # SQLite chat history
│   ├── llm.py          # Claude API calls
│   ├── rag.py          # document search
│   └── documents.py    # safe PDF/TXT reading and chunking
├── tests/              # automated tests
├── samples/            # sample document for trying the app
├── .streamlit/         # theme
├── requirements.txt
└── README.md
```

## Setup

1. Clone the repository and open the folder.
2. Create and activate a virtual environment:
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
4. (Optional) Turn on AI answers by creating a `.env` file in the project root:
   ```
   ANTHROPIC_API_KEY=your-key-here
   ```
   Get a key from the Anthropic Console. Without a key, the app still runs and document search works.
5. Run the app:
   ```powershell
   streamlit run app.py
   ```

## Running the Tests

```powershell
python -m pytest -v
```

The tests need no API key. They cover the database, document validation and chunking, search, and the input checks in the Claude module.

## Screenshots

| Landing page | Document Q&A |
|---|---|
| ![Landing page](docs/screenshots/landing.png) | ![Document Q&A](docs/screenshots/document-qa.png) |

## Limitations and Future Improvements

- Search uses keyword-based TF-IDF. Semantic embeddings would handle paraphrased questions better.
- Scanned (image-only) PDFs are not supported, because they would need OCR.
- Uploaded documents are kept in memory per session and are not saved between visits.
- Planned: user login, saved document libraries and embedding-based retrieval.

## License

