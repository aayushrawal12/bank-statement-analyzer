import os
import tempfile

# Use a throwaway SQLite DB and no real LLM key for tests. Must be set before the app is imported.
_db_file = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
os.environ["DATABASE_URL"] = f"sqlite:///{_db_file}"
os.environ["GEMINI_API_KEY"] = ""
os.environ["JWT_SECRET"] = "test-secret-at-least-32-bytes-long-xxxxxxxx"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import categorise as categorise_module  # noqa: E402
from app.main import app  # noqa: E402

FAKE_LLM_ANSWERS = {"INVOICE": "OTHER_INCOME", "STORE": "GROCERIES", "DAIRY": "GROCERIES",
                    "CHAAYOS": "FOOD_DINING", "HALDIRAM": "FOOD_DINING", "CULTFIT": "HEALTH"}


def fake_classifier(items):
    out = {}
    for item in items:
        for word, cat in FAKE_LLM_ANSWERS.items():
            if word in item["text"].upper():
                out[item["id"]] = cat
    return out  # anything not answered falls back to OTHER


@pytest.fixture(autouse=True)
def no_real_llm(monkeypatch):
    calls = []

    def recording(items):
        calls.append(items)
        return fake_classifier(items)

    monkeypatch.setattr(categorise_module, "classify_batch", recording)
    return calls


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def auth_headers(client):
    import uuid
    r = client.post("/api/auth/signup", json={"email": f"{uuid.uuid4().hex[:8]}@test.com", "password": "password123"})
    assert r.status_code == 201
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
