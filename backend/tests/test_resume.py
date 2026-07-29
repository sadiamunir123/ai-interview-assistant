import io


def test_resume_upload_rejects_unsupported_format(client, registered_user):
    headers = {"Authorization": f"Bearer {registered_user['token']}"}
    file = io.BytesIO(b"not a real resume")
    resp = client.post(
        "/api/v1/resume/upload",
        headers=headers,
        files={"file": ("resume.txt", file, "text/plain")},
    )
    assert resp.status_code == 400
    assert "pdf" in resp.json()["detail"].lower()


def test_resume_upload_requires_auth(client):
    file = io.BytesIO(b"%PDF-1.4 fake")
    resp = client.post("/api/v1/resume/upload", files={"file": ("resume.pdf", file, "application/pdf")})
    assert resp.status_code == 401


def test_list_resumes_empty_for_new_user(client, registered_user):
    headers = {"Authorization": f"Bearer {registered_user['token']}"}
    resp = client.get("/api/v1/resume", headers=headers)
    assert resp.status_code == 200
    assert resp.json() == []
