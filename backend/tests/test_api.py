from pathlib import Path

from app.config import settings

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_auth_flow(client):
    r = client.post("/api/auth/signup", json={"email": "Flow@Test.com", "password": "password123"})
    assert r.status_code == 201
    assert client.post("/api/auth/signup", json={"email": "flow@test.com", "password": "password123"}).status_code == 409
    assert client.post("/api/auth/login", json={"email": "flow@test.com", "password": "wrongpass1"}).status_code == 401
    tokens = client.post("/api/auth/login", json={"email": "flow@test.com", "password": "password123"}).json()
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['access_token']}"})
    assert me.json()["email"] == "flow@test.com"
    # a refresh token can't be used as an access token, and vice versa
    assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401
    assert "access_token" in client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]}).json()


def test_samples_need_no_login_and_use_cache(client, no_real_llm):
    assert len(client.get("/api/samples").json()) == 3
    r = client.get("/api/samples/salaried-two-emis").json()
    e = r["summary"]["eligibility"]
    assert r["bank"] == "ICICI"
    assert e["existing_emi_total"] == 8450 + 6200 and e["bounces"] == 1 and e["eligible"] is False
    first_calls = len(no_real_llm)
    # SBI sample shares merchants (SHARMA GENERAL STORE etc.) -> those come from cache, not the LLM again
    client.get("/api/samples/irregular-income")
    sent = [item["text"] for batch in no_real_llm[first_calls:] for item in batch]
    assert not any("SHARMA GENERAL STORE" in t for t in sent)


def test_llm_input_is_masked(client, no_real_llm):
    client.get("/api/samples/salaried-no-loans")
    for batch in no_real_llm:
        for item in batch:
            assert "@" not in item["text"] and not any(len(w) >= 6 and w.isdigit() for w in item["text"].replace("/", " ").split())


def test_upload_list_recategorise_delete(client, auth_headers):
    content = (SAMPLES / "sbi_irregular_income.csv").read_bytes()
    r = client.post("/api/analyses", headers=auth_headers, files={"file": ("mine.csv", content, "text/csv")})
    assert r.status_code == 201
    a = r.json()
    assert a["summary"]["eligibility"]["income_type"] == "irregular"
    assert client.get("/api/analyses", headers=auth_headers).json()[0]["id"] == a["id"]

    idx = next(i for i, t in enumerate(a["transactions"]) if t["category"] == "FOOD_DINING")
    before = a["summary"]["spend_by_category"]["FOOD_DINING"]
    upd = client.patch(f"/api/analyses/{a['id']}/transactions/{idx}", headers=auth_headers, json={"category": "SHOPPING"})
    assert upd.json()["summary"]["spend_by_category"]["FOOD_DINING"] < before
    bad = client.patch(f"/api/analyses/{a['id']}/transactions/{idx}", headers=auth_headers, json={"category": "SALARY"})
    assert bad.status_code == 422  # debit can't be salary

    assert client.delete(f"/api/analyses/{a['id']}", headers=auth_headers).status_code == 204
    assert client.get(f"/api/analyses/{a['id']}", headers=auth_headers).status_code == 404


def test_other_users_cannot_read_my_analysis(client, auth_headers):
    content = (SAMPLES / "hdfc_salaried_no_loans.csv").read_bytes()
    a = client.post("/api/analyses", headers=auth_headers, files={"file": ("a.csv", content, "text/csv")}).json()
    other = client.post("/api/auth/signup", json={"email": "other@test.com", "password": "password123"}).json()
    r = client.get(f"/api/analyses/{a['id']}", headers={"Authorization": f"Bearer {other['access_token']}"})
    assert r.status_code == 404


def test_upload_errors(client, auth_headers):
    assert client.post("/api/analyses", files={"file": ("a.csv", b"x", "text/csv")}).status_code == 401
    r = client.post("/api/analyses", headers=auth_headers, files={"file": ("a.pdf", b"%PDF", "application/pdf")})
    assert r.status_code == 422
    big = b"a" * (settings.max_upload_bytes + 1)
    assert client.post("/api/analyses", headers=auth_headers, files={"file": ("a.csv", big, "text/csv")}).status_code == 413


def test_rate_limit(client, auth_headers, monkeypatch):
    monkeypatch.setattr(settings, "rate_capacity", 2)
    content = (SAMPLES / "hdfc_salaried_no_loans.csv").read_bytes()
    codes = [client.post("/api/analyses", headers=auth_headers, files={"file": ("a.csv", content, "text/csv")}).status_code
             for _ in range(3)]
    assert codes == [201, 201, 429]


def test_recategorise_applies_to_whole_merchant(client, auth_headers):
    content = (SAMPLES / "sbi_irregular_income.csv").read_bytes()
    a = client.post("/api/analyses", headers=auth_headers, files={"file": ("m.csv", content, "text/csv")}).json()
    assert a["summary"]["eligibility"]["existing_emi_total"] == 3100
    idx = next(i for i, t in enumerate(a["transactions"]) if "TVS CREDIT" in t["description"])
    url = f"/api/analyses/{a['id']}/transactions/{idx}"

    one = client.patch(url, headers=auth_headers, json={"category": "OTHER", "apply_to_merchant": False}).json()
    assert one["summary"]["eligibility"]["existing_emi_total"] == 3100  # other months still look like an EMI

    all_ = client.patch(url, headers=auth_headers, json={"category": "OTHER"}).json()
    tvs = [t for t in all_["transactions"] if "TVS CREDIT" in t["description"]]
    assert all(t["category"] == "OTHER" and t["source"] == "user" for t in tvs)
    assert all_["summary"]["eligibility"]["existing_emi_total"] == 0
