from flask import Flask
from werkzeug.security import generate_password_hash
from config import Config
from database import init_db
from utils.helpers import utc_now
from validators.common import normalize_email


def seed_admin(db=None, email=None, password=None):
    if db is None:
        app = Flask(__name__)
        app.config.from_object(Config)
        db = init_db(app)

    admin_email = normalize_email(email or Config.ADMIN_EMAIL)
    admin_pw = password or Config.ADMIN_PASSWORD

    if db.users.find_one({"email": admin_email}):
        print(f"[INFO] Admin account '{admin_email}' already exists.")
        return

    now = utc_now()
    db.users.insert_one({
        "fullName": "System Administrator",
        "email": admin_email,
        "passwordHash": generate_password_hash(admin_pw),
        "role": "admin",
        "isActive": True,
        "preferences": {"notifications": True},
        "createdAt": now,
        "updatedAt": now,
        "lastLoginAt": None,
    })
    print(f"[SUCCESS] Admin account created: {admin_email}")


if __name__ == "__main__":
    seed_admin()
