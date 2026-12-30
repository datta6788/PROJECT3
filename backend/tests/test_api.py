"""HTTP contract and business-rule tests against the real ASGI app, without a listening port."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime

import httpx
import pytest

from app.main import create_app
from app.core.config import AppConfig

NOW = datetime(2026, 12, 27, 12, tzinfo=UTC)
BASE = "/api/v1"


class Client:
    def __init__(self, app):
        self.app = app

    def request(self, method, path, **kwargs):
        async def run():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=self.app), base_url="http://localhost"
            ) as client:
                return await client.request(method, path, **kwargs)
        return asyncio.run(run())

    def get(self, path, **kwargs):
        return self.request("GET", path, **kwargs)

    def patch(self, path, **kwargs):
        return self.request("PATCH", path, **kwargs)

    def post(self, path, **kwargs):
        return self.request("POST", path, **kwargs)


@pytest.fixture
def client():
    return Client(create_app(config=AppConfig(storage="memory"), clock=lambda: NOW))


def test_health_and_documentation(client):
    assert client.get(BASE + "/health").json() == {"status": "healthy", "mode": "demo", "storage": "memory"}
    assert client.get("/docs").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    for name in ("dashboard", "jobs", "applications", "responses", "profile", "settings", "health", "engines"):
        assert BASE + "/" + name in paths
    assert not any("submit" in path for path in paths)


def test_daily_dashboard(client):
    assert client.get(BASE + "/dashboard").json() == {
        "day": "2026-12-27", "timezone": "Asia/Kolkata", "jobs": 7,
        "applied": 1, "pending": 3, "newResponses": 1, "todaysResponses": 1,
    }
    old = client.get(BASE + "/dashboard", params={"day": "2026-12-26"}).json()
    assert (old["jobs"], old["applied"], old["pending"], old["newResponses"]) == (2, 1, 0, 1)


def test_dashboard_timezone_boundary():
    c = Client(create_app(config=AppConfig(storage="memory"), clock=lambda: datetime(2026, 12, 26, 19, tzinfo=UTC)))
    assert c.get(BASE + "/dashboard").json()["day"] == "2026-12-27"


def test_job_filters_and_pagination(client):
    result = client.get(BASE + "/jobs", params={"search": "  PYTHON ", "day": "2026-12-27", "workMode": "Remote"}).json()
    assert {job["id"] for job in result["items"]} == {"job-2", "job-7"}
    assert result["total"] == 2
    assert client.get(BASE + "/jobs", params={"jobType": "Internship"}).json()["total"] == 2
    page = client.get(BASE + "/jobs", params={"limit": 2, "offset": 1}).json()
    assert len(page["items"]) == 2 and page["total"] == 10 and page["offset"] == 1
    assert client.get(BASE + "/jobs", params={"search": "no-match"}).json()["items"] == []
    assert client.get(BASE + "/jobs/job-1").json()["workMode"] == "Hybrid"


@pytest.mark.parametrize("path", ["/jobs/unknown", "/applications/unknown", "/responses/unknown"])
def test_missing_resource(client, path):
    assert client.get(BASE + path).status_code == 404


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 201}, {"offset": -1}, {"day": "wrong"}, {"workMode": "wrong"}])
def test_invalid_job_query(client, params):
    assert client.get(BASE + "/jobs", params=params).status_code == 422


def test_application_list(client):
    data = client.get(BASE + "/applications", params={"status": "pending", "search": " Cedar "}).json()
    assert data["total"] == 1 and data["items"][0]["id"] == "app-2"
    assert data["summary"] == {"applied": 3, "pending": 2, "ready": 1, "approved": 0}
    assert client.get(BASE + "/applications", params={"status": "invalid"}).status_code == 422


def test_prepare_and_reject_duplicates(client):
    path = BASE + "/applications"
    assert client.post(path, json={"jobId": "unknown"}).status_code == 404
    assert client.post(path, json={"jobId": "job-1"}).status_code == 409
    result = client.post(path, json={"jobId": "job-5"})
    assert result.status_code == 201
    data = result.json()
    assert data["application"]["status"] == "ready" and data["application"]["appliedAt"] is None
    assert len(data["reviewToken"]) == 64
    assert client.post(path, json={"jobId": "job-5"}).status_code == 409


def test_concurrent_prepare(client):
    def prepare(_):
        return client.post(BASE + "/applications", json={"jobId": "job-5"}).status_code
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(prepare, range(2))) == [201, 409]


def test_pending_requires_answer_and_explicit_approval(client):
    path = BASE + "/applications/app-2"
    assert client.get(path).json()["reviewToken"] is None
    assert client.post(path + "/approve", json={"confirmed": True, "reviewToken": "a" * 64}).status_code == 409
    assert client.patch(path + "/answer", json={"answer": "   "}).status_code == 422
    ready = client.patch(path + "/answer", json={"answer": "  Expected CTC: 6 LPA  "}).json()
    assert ready["application"]["status"] == "ready"
    assert ready["application"]["answer"] == "Expected CTC: 6 LPA"
    assert ready["application"]["appliedAt"] is None
    token = ready["reviewToken"]
    assert client.patch(path + "/answer", json={"answer": "different"}).status_code == 409
    assert client.post(path + "/approve", json={"confirmed": "true", "reviewToken": token}).status_code == 422
    assert client.post(path + "/approve", json={"confirmed": False, "reviewToken": token}).status_code == 422
    assert client.post(path + "/approve", json={"confirmed": True}).status_code == 422
    done = client.post(path + "/approve", json={"confirmed": True, "reviewToken": token}).json()
    assert done["application"]["status"] == "approved"
    assert done["application"]["approvedAt"] and done["application"]["appliedAt"] is None
    assert done["approval"]["mode"] == "demo"
    assert done["approval"]["snapshot"]["answer"] == "Expected CTC: 6 LPA"
    assert client.post(path + "/approve", json={"confirmed": True, "reviewToken": token}).status_code == 409
    assert client.get(path).json() == done
    assert client.get(BASE + "/dashboard").json()["applied"] == 1
    assert client.get(BASE + "/dashboard").json()["pending"] == 3


def test_stale_review_and_immutable_approval(client):
    path = BASE + "/applications/app-3"
    token = client.get(path).json()["reviewToken"]
    assert client.patch(BASE + "/profile", json={"name": "Demo Applicant"}).status_code == 200
    assert client.post(path + "/approve", json={"confirmed": True, "reviewToken": token}).status_code == 409
    latest = client.get(path).json()["reviewToken"]
    assert token != latest
    approved = client.post(path + "/approve", json={"confirmed": True, "reviewToken": latest}).json()
    assert approved["profile"]["name"] == "Demo Applicant"
    client.patch(BASE + "/profile", json={"name": "Changed"})
    assert client.get(path).json() == approved


def test_profile_partial_updates(client):
    url = BASE + "/profile"
    result = client.patch(url, json={"name": "  Demo  ", "email": "demo@example.test", "graduationYear": "2026", "resumeName": "cv.pdf"})
    assert result.status_code == 200 and result.json()["name"] == "Demo"
    changed = client.patch(url, json={"location": "Hyderabad"}).json()
    assert changed["email"] == "demo@example.test" and changed["location"] == "Hyderabad"
    assert client.patch(url, json={"email": ""}).json()["email"] == ""


@pytest.mark.parametrize("body", [
    {"email": "bad"}, {"graduationYear": "26"}, {"linkedin": "javascript:hello"},
    {"github": "https://user:password@example.test"}, {"portfolio": "https://example.test:bad"},
    {"resumeName": "../cv.pdf"}, {"resumeName": "cv.exe"}, {"email": None}, {"role": "admin"},
])
def test_profile_invalid_patch_does_not_mutate(client, body):
    url = BASE + "/profile"
    before = client.get(url).json()
    assert client.patch(url, json={"name": "Changed", **body}).status_code == 422
    assert client.get(url).json() == before


@pytest.mark.parametrize("value", [0, 1001, 1.5, True, "25"])
def test_settings_limit(client, value):
    assert client.patch(BASE + "/settings", json={"dailyLimit": value}).status_code == 422


def test_settings_validate_merged_state(client):
    url = BASE + "/settings"
    before = client.get(url).json()
    assert client.patch(url, json={"collectionTime": ""}).status_code == 422
    assert client.get(url).json() == before
    assert client.patch(url, json={"collectionScheduled": False, "collectionTime": "", "dailyLimit": 1000}).status_code == 200
    assert client.patch(url, json={"collectionScheduled": True}).status_code == 422
    assert client.patch(url, json={"collectionScheduled": True, "collectionTime": "09:30"}).status_code == 200
    assert client.patch(url, json={"collectionTime": "25:00"}).status_code == 422
    assert client.patch(url, json={"dailyLimit": None}).status_code == 422


def test_responses_and_read_state(client):
    url = BASE + "/responses"
    result = client.get(url).json()
    assert result["total"] == 3 and result["summary"] == {"newResponses": 2, "received": 2, "awaiting": 1}
    assert client.get(url, params={"status": "awaiting"}).json()["items"][0]["response"] is None
    assert client.get(url, params={"search": " NEXT STEPS ", "status": "received"}).json()["total"] == 1
    assert client.patch(url + "/mail-1/read", json={"read": "true"}).status_code == 422
    assert client.patch(url + "/mail-1/read", json={"read": True}).json()["read"] is True
    assert client.get(url).json()["summary"]["newResponses"] == 1
    assert client.get(BASE + "/dashboard").json()["newResponses"] == 0


def test_multiple_responses_for_one_application(client):
    repo = client.app.state.repository
    mail = repo.get_response("mail-1").model_copy(update={"id": "mail-3"})
    repo.save_response(mail)
    result = client.get(BASE + "/responses").json()
    assert result["total"] == 4
    assert result["summary"] == {"newResponses": 3, "received": 2, "awaiting": 1}


def test_engines_not_connected(client):
    result = client.get(BASE + "/engines").json()
    assert len(result) == 2 and all(not e["running"] and e["status"] == "not_connected" for e in result)
    for engine in ("collection", "application"):
        for action in ("start", "stop"):
            assert client.post(BASE + f"/engines/{engine}/{action}").status_code == 501


def test_local_origin_and_host(client):
    url = BASE + "/health"
    allowed = client.get(url, headers={"Origin": "http://127.0.0.1:5173"})
    assert allowed.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
    assert "access-control-allow-origin" not in client.get(url, headers={"Origin": "https://other.example"}).headers
    assert client.get(url, headers={"Host": "other.example"}).status_code == 400


def test_new_backend_has_fresh_memory(client):
    client.patch(BASE + "/profile", json={"name": "Demo"})
    fresh = Client(create_app(config=AppConfig(storage="memory"), clock=lambda: NOW))
    assert fresh.get(BASE + "/profile").json()["name"] == ""
