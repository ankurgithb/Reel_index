"""The web app: wires the parser, search and security together."""
import threading
from dataclasses import asdict
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app import config
from app.parser import BadExport, parse_export
from app.search import Index, store
from app.security import ProtectionMiddleware, SecurityHeadersMiddleware

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"
indexing_slots = threading.Semaphore(config.MAX_PARALLEL_INDEXING)

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

# The last one added runs first.
app.add_middleware(ProtectionMiddleware)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=config.ALLOWED_HOSTS)
app.add_middleware(SecurityHeadersMiddleware)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=config.MAX_QUERY_LENGTH)
    min_score: float = Field(config.MIN_SIMILARITY, ge=0, le=1)  # cosine limit


def build_index(raw):
    if not indexing_slots.acquire(blocking=False):
        raise HTTPException(503, "Server is busy. Try again in a minute.")
    try:
        return Index(parse_export(raw))
    except BadExport as error:
        raise HTTPException(400, str(error))
    finally:
        indexing_slots.release()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/api/upload")
async def upload(request: Request):
    # Requiring this type also blocks plain cross-site form posts.
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        raise HTTPException(415, "Send a JSON file.")
    raw = bytearray()
    async for chunk in request.stream():  # count real bytes, not the claimed size
        raw.extend(chunk)
        if len(raw) > config.MAX_UPLOAD_BYTES:
            raise HTTPException(413, "File is too large.")
    index = await run_in_threadpool(build_index, bytes(raw))
    return {"token": store.add(index), "count": len(index.reels)}


@app.post("/api/search")
def search(body: SearchRequest, x_session_token: str = Header("")):
    index = store.get(x_session_token)
    if index is None:
        raise HTTPException(404, "Session expired. Upload your file again.")
    matches = index.search(body.query, body.min_score)
    return {"results": [{**asdict(r), "score": round(s, 2), "exact": e} for r, s, e in matches]}


@app.delete("/api/session")
def forget(x_session_token: str = Header("")):
    store.remove(x_session_token)
    return {"status": "deleted"}


app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")