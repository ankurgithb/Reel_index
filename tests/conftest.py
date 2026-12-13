import json

import numpy as np
import pytest

from app import search
from app.security import limiter


def garble(text):
    """Encode text the way Instagram's export does."""
    return text.encode("utf-8").decode("latin-1")


@pytest.fixture
def export():
    entry = {
        "timestamp": 1797067134,
        "media": [],
        "label_values": [
            {"label": "URL", "value": "https://www.instagram.com/reel/DfFNlWkzNBA/"},
            {"label": "Caption", "value": garble("Marda Lalkare😂🐶 #ᴛʀᴇɴᴅɪɴɢᴘᴏsᴛ")},
            {"title": "Hashtags", "dict": [{"title": "", "dict": [{"label": "Name", "value": "trendingreels"}]}]},
            {"title": "Owner", "dict": [{"title": "", "dict": [
                {"label": "Name", "value": "Dog Videos"},
                {"label": "Username", "value": "dog.videos"}]}]},
        ],
    }
    return json.dumps([entry]).encode()


@pytest.fixture(autouse=True)
def isolate(monkeypatch):
    # A stand-in model so tests run offline and fast.
    monkeypatch.setattr(search, "embed", lambda texts: np.zeros((len(texts), 4)))
    limiter.hits.clear()
