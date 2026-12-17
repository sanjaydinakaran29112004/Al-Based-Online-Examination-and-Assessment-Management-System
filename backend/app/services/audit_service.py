from app.database import get_db
from app.utils.helpers import utc_now, to_object_id


def log_audit(actor_id, action, resource_type, resource_id=None, outcome="success", metadata=None):
    try:
        db = get_db()
        doc = {
            "actorId": to_object_id(actor_id) if isinstance(actor_id, str) else actor_id,
            "action": action,
            "resourceType": resource_type,
            "resourceId": str(resource_id) if resource_id is not None else None,
            "outcome": outcome,
            "metadata": metadata or {},
            "createdAt": utc_now(),
        }
        db.audit_logs.insert_one(doc)
    except Exception:
        # Audit logging should not crash primary business flows
        pass
