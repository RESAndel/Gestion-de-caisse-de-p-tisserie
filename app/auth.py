from functools import wraps

from flask import abort
from flask_login import current_user, login_required

from .models import Role


ROLE_ORDER = {
    Role.CAISSIER: 1,
    Role.GERANT: 2,
    Role.ADMIN: 3,
}


def roles_required(*roles):
    normalized = {role if isinstance(role, Role) else Role(role) for role in roles}

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if current_user.role not in normalized:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def min_role_required(role):
    required = role if isinstance(role, Role) else Role(role)

    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if ROLE_ORDER[current_user.role] < ROLE_ORDER[required]:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator
