def test_health_and_platform_info(client):
    r1 = client.get("/api/v1/health")
    assert r1.status_code == 200
    assert r1.json()["success"] is True

    r2 = client.get("/api/v1/public/platform-info")
    assert r2.status_code == 200
    assert r2.json()["data"]["appName"] == "ExamAI"


def test_student_registration_and_duplicate_prevention(client):
    payload = {
        "fullName": "Aarav Patel",
        "email": "aarav@test.edu",
        "password": "Password1",
    }
    res = client.post("/api/v1/auth/register", json=payload)
    assert res.status_code == 201
    assert res.json()["data"]["role"] == "student"
    assert "passwordHash" not in res.json()["data"]

    dup = client.post("/api/v1/auth/register", json=payload)
    assert dup.status_code == 409


def test_login_invalid_credentials(client):
    res = client.post("/api/v1/auth/login", json={"email": "none@test.edu", "password": "WrongPassword1"})
    assert res.status_code == 401


def test_rbac_enforcement(client, db, student_auth, admin_auth):
    _, stu_headers = student_auth
    adm_id, adm_headers = admin_auth

    # Student cannot access admin users or create departments
    assert client.get("/api/v1/admin/users", headers=stu_headers).status_code == 403
    assert client.post("/api/v1/departments", json={"name": "CS", "code": "CS"}, headers=stu_headers).status_code == 403

    # Admin can create department and access faculty/student endpoints
    res = client.post("/api/v1/departments", json={"name": "Computer Science", "code": "CSE"}, headers=adm_headers)
    assert res.status_code == 201
    assert res.json()["data"]["code"] == "CSE"
    assert client.get("/api/v1/analytics/faculty", headers=adm_headers).status_code == 200
    assert client.get("/api/v1/analytics/student", headers=adm_headers).status_code == 200

    # Case-insensitive "Admin" role in DB still has full access
    from bson import ObjectId
    db.users.update_one({"_id": ObjectId(adm_id)}, {"$set": {"role": "Admin"}})
    res2 = client.post("/api/v1/departments", json={"name": "Information Technology", "code": "IT"}, headers=adm_headers)
    assert res2.status_code == 201


def test_token_revocation_on_logout(client, student_auth):
    _, stu_headers = student_auth
    me1 = client.get("/api/v1/auth/me", headers=stu_headers)
    assert me1.status_code == 200

    out = client.post("/api/v1/auth/logout", headers=stu_headers)
    assert out.status_code == 200

    me2 = client.get("/api/v1/auth/me", headers=stu_headers)
    assert me2.status_code == 401


def test_forgot_and_reset_password(client, student_auth):
    # Request password reset for seeded student
    res = client.post("/api/v1/auth/forgot-password", json={"email": "student1@test.edu"})
    assert res.status_code == 200
    token = res.json()["data"].get("devResetToken")
    assert token

    # Reset password using token
    rst = client.post("/api/v1/auth/reset-password", json={"token": token, "newPassword": "NewPassword9"})
    assert rst.status_code == 200

    # Login with new password succeeds
    login_new = client.post("/api/v1/auth/login", json={"email": "student1@test.edu", "password": "NewPassword9"})
    assert login_new.status_code == 200


def test_admin_create_update_delete_faculty_and_student(client, admin_auth):
    _, adm_h = admin_auth

    # Create faculty
    fac = client.post("/api/v1/admin/users", json={
        "fullName": "Dr. Vikram", "email": "vikram@test.edu", "password": "Password1", "role": "faculty", "employeeId": "FAC999"
    }, headers=adm_h)
    assert fac.status_code == 201
    fac_id = fac.json()["data"]["id"]

    # Update faculty
    upd = client.patch(f"/api/v1/admin/users/{fac_id}", json={"fullName": "Dr. Vikram S"}, headers=adm_h)
    assert upd.status_code == 200
    assert upd.json()["data"]["fullName"] == "Dr. Vikram S"

    # Delete faculty
    dlt = client.delete(f"/api/v1/admin/users/{fac_id}", headers=adm_h)
    assert dlt.status_code == 200
