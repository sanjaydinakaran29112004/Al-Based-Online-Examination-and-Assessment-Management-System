from pymongo import MongoClient
from pymongo.errors import PyMongoError

_client = None
_db = None


def init_db(app, custom_db=None):
    global _client, _db
    if custom_db is not None:
        _db = custom_db
        return _db

    _client = MongoClient(
        app.config["MONGO_URI"],
        serverSelectionTimeoutMS=2000,
        connectTimeoutMS=2000,
        tz_aware=True,
    )
    _db = _client[app.config["MONGO_DB_NAME"]]
    return _db


def get_db():
    if _db is None:
        raise RuntimeError("Database has not been initialized. Call init_db(app) first.")
    return _db


def check_db_health():
    try:
        if _db is None:
            return False, "Database not initialized"
        _db.command("ping")
        return True, "Connected"
    except PyMongoError as exc:
        return False, str(exc)
    except Exception as exc:
        return False, str(exc)
