from flask_login import current_user

from ..extensions import db
from ..models import ActionLog


def log_action(action, details=None, user_id=None):
    actor_id = user_id
    if actor_id is None and current_user and not current_user.is_anonymous:
        actor_id = current_user.id
    db.session.add(ActionLog(user_id=actor_id, action=action, details=details))
