import json

import httpx
from fastapi.testclient import TestClient

from src.v2t import knowledge_import
from src.v2t.api.app import create_app
from src.v2t.container import Settings, build_service


def test_import_requires_remote_token_and_stores_vectors_once(monkeypatch):
    created = []
    vector_calls = []
    settings = Settings(provider="openai", extractor_mode="rules", openai_api_key="test-openai-key",
                        treatment_supabase_url="https://kb.example.test", treatment_supabase_key="test-kb-key",
                        knowledge_import_token="test-access-token")
    api = TestClient(create_app(build_service(settings), settings))
    body = {"url": "https://public.example.test/a", "category": "rehabilitation_follow_up"}
    monkeypatch.setattr(knowledge_import, "fetch_public", lambda url: (
        url, "text/html", b"<title>Reference</title><nav><svg><title>Logo</title></svg> Menu</nav>"
        b"<h2>Follow-up</h2><p>Document text.</p>",
    ))
    assert api.post("/v2t/v2/knowledge/import", json=body).status_code == 403

    def get(client, url, *, params):
        assert client.headers["apikey"] == "test-kb-key"
        assert params["embedding_model"] == "eq.text-embedding-3-small"
        return httpx.Response(200, request=httpx.Request("GET", url),
                              json=[{"chunk_id": "present"}] if created else [])

    def post(client, url, *, json, headers=None):
        if url.endswith("/embeddings"):
            assert client.headers["authorization"] == "Bearer test-openai-key"
            assert json["input"] == ["Document text."]
            assert json["dimensions"] == 1024
            vector_calls.append(json["input"])
            return httpx.Response(200, request=httpx.Request("POST", url),
                                  json={"data": [{"index": 0, "embedding": [0.1] * 1024}]})
        assert client.headers["apikey"] == "test-kb-key"
        assert headers and "return=minimal" in headers["Prefer"]
        created.append((url, json))
        return httpx.Response(201, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx.Client, "get", get)
    real_post = httpx.Client.post

    def dispatch(client, url, *args, **kwargs):
        if client is api:
            return real_post(client, url, *args, **kwargs)
        return post(client, url, **kwargs)

    monkeypatch.setattr(httpx.Client, "post", dispatch)
    headers = {"X-Knowledge-Import-Token": "test-access-token"}
    response = api.post("/v2t/v2/knowledge/import", json=body, headers=headers)
    assert response.status_code == 200
    assert response.json()["title"] == "Reference"
    assert response.json()["chunks"] == 1 and not response.json()["reused"]
    doc_url, doc = created[0]
    chunk_url, (chunk,) = created[1]
    assert doc_url.endswith("/kb_staging_documents") and chunk_url.endswith("/kb_staging_chunks")
    assert chunk["document_id"] == doc["document_id"]
    assert chunk["section"] == "Reference › Follow-up"
    assert chunk["category"] == "rehabilitation_follow_up" and len(json.loads(chunk["embedding"])) == 1024
    repeated = api.post("/v2t/v2/knowledge/import", json=body, headers=headers)
    assert repeated.status_code == 200 and repeated.json()["reused"]
    assert len(created) == 2 and len(vector_calls) == 1


def test_html_import_keeps_each_passage_under_its_own_heading():
    title, chunks = knowledge_import.extract_document(
        "https://public.example.test/guide", "text/html",
        b"<title>Reference</title><h1>Sciatica</h1><h2>Exercise</h2><p>Activity text.</p>"
        b"<h2>When to seek help</h2><p>Follow-up text.</p><h2>Other</h2><p>General text.</p>",
    )
    assert title == "Reference"
    assert [chunk.text for chunk in chunks] == ["Activity text.", "Follow-up text.", "General text."]
    assert [knowledge_import.passage_category(chunk.heading, "other") for chunk in chunks] == [
        "treatment_indications", "rehabilitation_follow_up", "other",
    ]
    assert chunks[1].heading == "Sciatica › When to seek help"


def test_import_excludes_non_public_addresses():
    for address in ("127.0.0.1", "10.1.2.3", "::1", "::ffff:10.1.2.3", "224.0.0.1"):
        assert not knowledge_import.public_ip(address)
