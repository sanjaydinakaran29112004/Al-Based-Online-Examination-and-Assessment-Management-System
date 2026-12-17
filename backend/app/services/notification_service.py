from app.database import get_db
from app.utils.helpers import utc_now, to_object_id


def create_notification(user_id, n_type, title, message):
    db = get_db()
    uid = to_object_id(user_id)
    if not uid:
        return None
    doc = {
        "userId": uid,
        "type": n_type,
        "title": title,
        "message": message,
        "isRead": False,
        "createdAt": utc_now(),
        "readAt": None,
    }
    res = db.notifications.insert_one(doc)
    return str(res.inserted_id)


def notify_users(user_ids, n_type, title, message):
    db = get_db()
    now = utc_now()
    docs = []
    for uid in user_ids:
        oid = to_object_id(uid)
        if oid:
            docs.append({
                "userId": oid,
                "type": n_type,
                "title": title,
                "message": message,
                "isRead": False,
                "createdAt": now,
                "readAt": None,
            })
    if docs:
        db.notifications.insert_many(docs)
