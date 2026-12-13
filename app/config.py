"""Every setting in one place, overridable with environment variables."""
import os

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

MODEL_NAME = os.getenv("MODEL_NAME", "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2")

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "30")) * 1024 * 1024
MAX_REELS = int(os.getenv("MAX_REELS", "20000"))
MAX_QUERY_LENGTH = 200
MAX_RESULTS = 30
MIN_SIMILARITY = 0.35

# Uploaded data lives in memory only and is dropped after this long.
SESSION_TTL_SECONDS = 60 * 60
MAX_SESSIONS = 20
MAX_PARALLEL_INDEXING = 2

# Requests allowed per IP address: (count, window in seconds)
RATE_LIMITS = {"upload": (5, 600), "search": (60, 60), "other": (120, 60)}
