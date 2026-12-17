def test_health_and_platform_info(client):
    r1 = client.get("/api/v1/health")
    assert r1.status_code == 200
    assert r1.get_json()["success"] is True

    r2 = client.get("/api/v1/public/platform-info")
    assert r2.status_code == 200
    assert r2.get_json()["data"]["appName"] == "ExamAI"


def test_student_registration_and_duplicate_prevention(client):
    payload = {
        "fullName": "Aarav Patel",
        "email": "aarav@test.edu",
        "password": "Password1",
    }
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 201
    assert res.get_json()["data"]["role"] == "student"
    assert "passwordHash" not in res.get_json()["data"]

    dup = client.post("/api/v1/auth/register", json=payload)
    assert dup.status_code == 409


def test_login_invalid_credentials(client):
    res = client.post("/api/v1/auth/login", json={"email": "none@test.edu", "password": "WrongPassword1"})
    assert res.status_code == 401


def test_rbac_enforcement(client, student_auth, admin_auth):
    _, stu_headers = student_auth
    _, adm_headers = admin_auth

    # Student cannot access admin users or create departments
    assert client.get("/api/v1/admin/users", headers=stu_headers).status_code == 403
    assert client.post("/api/v1/departments", json={"name": "CS", "code": "CS"}, headers=stu_headers).status_code == 403

    # Admin can create department
    res = client.post("/api/v1/departments", json={"name": "Computer Science", "code": "CSE"}, headers=adm_headers)
    assert res.status_code == 201
    assert res.get_json()["data"]["code"] == "CSE"


def test_token_revocation_on_logout(client, student_auth):
    _, stu_headers = student_auth
    me1 = client.get("/api/v1/auth/me", headers=stu_headers)
    assert me1.status_code == 200

    out = client.post("/api/v1/auth/logout", headers=stu_headers)
    assert out.status_code == 200

    me2 = client.get("/api/v1/auth/me", headers=stu_headers)
    assert me2.status_code == 401
