from fastapi.testclient import TestClient

from app.main import app
from app.parser import parse_export

client = TestClient(app, base_url="http://localhost", headers={"user-agent": "Mozilla/5.0"})
JSON = {"content-type": "application/json"}


def test_parser_repairs_text(export):
    reel = parse_export(export)[0]
    assert "😂" in reel.caption
    assert reel.username == "dog.videos"
    assert "trendingreels" in reel.hashtags
    assert "trendingpost" in reel.text()


def test_upload_search_delete(export):
    token = client.post("/api/upload", content=export, headers=JSON).json()["token"]
    auth = {"x-session-token": token}
    for query in ("dog.videos", "#trendingpost", "lalkare"):
        assert len(client.post("/api/search", json={"query": query}, headers=auth).json()["results"]) == 1
    client.delete("/api/session", headers=auth)
    assert client.post("/api/search", json={"query": "dog"}, headers=auth).status_code == 404


def test_bad_uploads():
    for body in (b"not json", b"{}", b"[" * 100_000, b'[{"label_values":[{"label":"URL","value":"javascript:alert(1)"}]}]'):
        assert client.post("/api/upload", content=body, headers=JSON).status_code == 400
        from app.security import limiter
        limiter.hits.clear()
    assert client.post("/api/upload", content=b"[]").status_code == 415


def test_throttling_and_bots(export):
    codes = [client.post("/api/upload", content=export, headers=JSON).status_code for _ in range(6)]
    assert codes == [200] * 5 + [429]
    r = client.post("/api/search", json={"query": "x"}, headers={"user-agent": "curl/8"})
    assert r.status_code == 403
    assert r.headers["x-frame-options"] == "DENY"
