"""Retrieval for RAG: find the document chunks most relevant to a question."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

TOP_K = 4          # how many chunks to return at most
MIN_SCORE = 0.08   # chunks scoring below this are treated as "not relevant"


class DocumentIndex:
    """A searchable index built from document chunks."""

    def __init__(self, chunks: list[dict]):
        if not chunks:
            raise ValueError("Cannot build an index with no chunks.")
        self.chunks = chunks
        self._vectorizer = TfidfVectorizer(
            stop_words="english", ngram_range=(1, 2), sublinear_tf=True
        )
        self._matrix = self._vectorizer.fit_transform(c["text"] for c in chunks)

    def search(
        self, question: str, top_k: int = TOP_K, min_score: float = MIN_SCORE
    ) -> list[dict]:
        """Return the best matching chunks, most relevant first."""
        question = (question or "").strip()
        if not question:
            return []
        query_vector = self._vectorizer.transform([question])
        scores = cosine_similarity(query_vector, self._matrix).ravel()
        best_first = scores.argsort()[::-1][:top_k]
        results = []
        for index in best_first:
            if scores[index] >= min_score:
                results.append({**self.chunks[index], "score": round(float(scores[index]), 3)})
        return results


def build_index(chunks: list[dict]) -> DocumentIndex | None:
    """Build an index, or return None if there is nothing searchable."""
    if not chunks:
        return None
    try:
        return DocumentIndex(chunks)
    except ValueError:
        return None


def format_sources(results: list[dict]) -> str:
    """Make a short, de-duplicated source label like 'rules.pdf (page 3)'."""
    labels = []
    for result in results:
        label = f"{result['source']} (page {result['page']})"
        if label not in labels:
            labels.append(label)
    return ", ".join(labels)