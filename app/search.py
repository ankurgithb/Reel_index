"""Index reels with sentence-transformers and search them."""
import secrets
import threading
import time
from functools import lru_cache

import numpy as np

from app import config
from app.parser import normalize


@lru_cache(maxsize=1)
def get_model():
    """Load once, on first use. The first run downloads the model."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(config.MODEL_NAME)


def embed(texts):
    return get_model().encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)


class Index:
    def __init__(self, reels):
        self.reels = reels
        self.texts = [r.text() for r in reels]
        self.vectors = np.asarray(embed(self.texts))
        self.created = time.monotonic()

    def search(self, query, min_score=config.MIN_SIMILARITY):
        """Return (reel, cosine score, exact match) tuples, best first."""
        query = normalize(query).strip()
        words = [w.lstrip("#@") for w in query.split()]
        words = [w for w in words if w]
        if not words:
            return []
        similarity = self.vectors @ np.asarray(embed([query]))[0]

        matches = []
        for i, text in enumerate(self.texts):
            score = float(similarity[i])
            exact = all(w in text for w in words)  # e.g. an account name
            if exact or score >= min_score:
                matches.append((exact, score, i))
        matches.sort(reverse=True)  # exact matches first, then by score
        return [(self.reels[i], score, exact) for exact, score, i in matches[: config.MAX_RESULTS]]


class SessionStore:
    """Each visitor gets a random token. Only that token can read their reels."""

    def __init__(self):
        self._items = {}
        self._lock = threading.Lock()

    def _expire(self):
        cutoff = time.monotonic() - config.SESSION_TTL_SECONDS
        for token in [t for t, i in self._items.items() if i.created < cutoff]:
            del self._items[token]

    def add(self, index):
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._expire()
            while len(self._items) >= config.MAX_SESSIONS:
                del self._items[next(iter(self._items))]  # oldest first
            self._items[token] = index
        return token

    def get(self, token):
        with self._lock:
            self._expire()
            return self._items.get(token)

    def remove(self, token):
        with self._lock:
            self._items.pop(token, None)


store = SessionStore()