import sys
import os
import pytest
import mongomock
from fastapi.testclient import TestClient
from werkzeug.security import generate_password_hash

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.main import create_app
from app.config import TestSettings
from app.utils.helpers import utc_now


@pytest.fixture
def db():
    client = mongomock.MongoClient()
    return client["examai_test_db"]


@pytest.fixture
def app(db):
    return create_app(TestSettings, custom_db=db)


@pytest.fixture
def client(app):
    return TestClient(app)


def _create_user_and_login(client, db, full_name, email, password, role):
    now = utc_now()
    uid = db.users.insert_one({
        "fullName": full_name,
        "email": email,
        "passwordHash": generate_password_hash(password),
        "role": role,
        "isActive": True,
        "preferences": {"notifications": True},
        "createdAt": now,
        "updatedAt": now,
        "lastLoginAt": None,
    }).inserted_id
    if role == "student":
        db.students.insert_one({
            "userId": uid,
            "registrationNumber": f"REG-{str(uid)[-6:]}",
            "status": "active",
            "enrollmentDate": now,
        })
    elif role == "faculty":
        db.faculty.insert_one({
            "userId": uid,
            "employeeId": f"FAC-{str(uid)[-6:]}",
            "assignedSubjects": [],
            "status": "active",
        })
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    token = res.json()["data"]["accessToken"]
    return str(uid), {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_auth(client, db):
    return _create_user_and_login(client, db, "Test Admin", "admin@test.edu", "Admin@123", "admin")


@pytest.fixture
def faculty_auth(client, db):
    return _create_user_and_login(client, db, "Test Faculty", "faculty@test.edu", "Faculty@123", "faculty")


@pytest.fixture
def student_auth(client, db):
    return _create_user_and_login(client, db, "Test Student", "student1@test.edu", "Student@123", "student")


@pytest.fixture
def other_student_auth(client, db):
    return _create_user_and_login(client, db, "Other Student", "student2@test.edu", "Student@123", "student")
