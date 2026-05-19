from ..extensions import db
from ..models import Role, User
from .audit_service import log_action


class UserService:
    def create_user(self, nom, email, password, role, actif=True):
        if not password:
            raise ValueError("Le mot de passe est obligatoire.")
        user = User(nom=nom.strip(), email=email.strip().lower(), role=Role(role), actif=bool(actif))
        user.set_password(password)
        db.session.add(user)
        log_action("user.creation", f"Utilisateur: {user.email}")
        db.session.commit()
        return user

    def update_user(self, user, nom, email, role, actif=True, password=None):
        user.nom = nom.strip()
        user.email = email.strip().lower()
        user.role = Role(role)
        user.actif = bool(actif)
        if password:
            user.set_password(password)
        log_action("user.modification", f"Utilisateur #{user.id}")
        db.session.commit()
        return user
