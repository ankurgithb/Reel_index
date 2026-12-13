# Find Reel (ReelIndex)

Search your liked Instagram reels by account name, caption, hashtag, or what you remember about them.

## Features
- Upload Instagram's `liked_posts.json` export
- Exact word matching plus meaning-based search with sentence-transformers
- Adjustable cosine similarity limit
- Open any result on Instagram
- Embeddings run on your own server, with no paid AI API

## Tech stack
Python, FastAPI, sentence-transformers, NumPy, and plain HTML, CSS and JavaScript.

## Run locally
Needs Python 3.10 or newer.

**macOS / Linux**
```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m uvicorn app.main:app --reload
```

**Windows (PowerShell)**
```powershell
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m uvicorn app.main:app --reload
```

Open http://localhost:8000. The first upload downloads the model, so it takes longer.

## Get your Instagram data
1. Open Instagram → Profile → Menu (≡) → Accounts Center.
2. Go to Your information and permissions → Export your information → Create export.
3. Select your profile and choose Export to device.
4. Set Date range to All time and Format to JSON (optionally select only Likes).
5. Download and extract the ZIP, then upload `liked_posts.json`.

## Project structure
| File | Purpose |
|---|---|
| `app/config.py` | Limits and settings |
| `app/parser.py` | Reads and cleans the Instagram JSON |
| `app/search.py` | Indexing, search and temporary sessions |
| `app/security.py` | Security headers, rate limiting and bot filter |
| `app/main.py` | API routes |
| `static/` | Web page |
| `tests/` | Automated tests |

## Tests
```bash
.venv/bin/python -m pytest
```
On Windows, use `.venv\Scripts\python -m pytest`.

## Privacy and security
- Uploaded data is indexed in memory, not saved to a database, and expires after one hour.
- Each upload gets its own random access token.
- Protection against clickjacking, MIME sniffing and script injection.
- Upload size limit, per-IP rate limiting and a basic bot filter.

## Settings
Set these as environment variables (`.env` files are not loaded automatically).

| Variable | Default |
|---|---|
| `ALLOWED_HOSTS` | `localhost,127.0.0.1` |
| `MAX_UPLOAD_MB` | `30` |
| `MAX_REELS` | `20000` |
| `MODEL_NAME` | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` |

