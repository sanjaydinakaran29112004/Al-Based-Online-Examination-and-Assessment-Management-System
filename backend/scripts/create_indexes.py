from pymongo import ASCENDING, DESCENDING
from config import Config
from database import init_db, get_db
from flask import Flask


def create_indexes(db=None):
    if db is None:
        app = Flask(__name__)
        app.config.from_object(Config)
        db = init_db(app)

    db.users.create_index([("email", ASCENDING)], unique=True)
    db.students.create_index([("registrationNumber", ASCENDING)], unique=True)
    db.students.create_index([("userId", ASCENDING)], unique=True)
    db.faculty.create_index([("employeeId", ASCENDING)], unique=True)
    db.faculty.create_index([("userId", ASCENDING)], unique=True)
    db.departments.create_index([("code", ASCENDING)], unique=True)
    db.courses.create_index([("code", ASCENDING)], unique=True)
    db.subjects.create_index([("code", ASCENDING)], unique=True)
    db.examinations.create_index([("code", ASCENDING)], unique=True)
    db.exam_assignments.create_index([("examinationId", ASCENDING), ("studentId", ASCENDING)], unique=True)
    db.exam_attempts.create_index([("examinationId", ASCENDING), ("studentId", ASCENDING), ("attemptNumber", ASCENDING)], unique=True)
    db.student_answers.create_index([("attemptId", ASCENDING), ("questionId", ASCENDING)], unique=True)
    db.evaluations.create_index([("attemptId", ASCENDING), ("questionId", ASCENDING)], unique=True)
    db.results.create_index([("studentId", ASCENDING), ("status", ASCENDING)])
    db.results.create_index([("attemptId", ASCENDING)], unique=True)
    db.notifications.create_index([("userId", ASCENDING), ("isRead", ASCENDING)])
    db.audit_logs.create_index([("createdAt", DESCENDING)])
    db.revoked_tokens.create_index([("tokenId", ASCENDING)], unique=True)
    db.revoked_tokens.create_index([("expiresAt", ASCENDING)], expireAfterSeconds=0)
    print("[SUCCESS] MongoDB indexes created.")


if __name__ == "__main__":
    create_indexes()
