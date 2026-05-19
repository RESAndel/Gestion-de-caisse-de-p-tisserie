from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import login_required, login_user, logout_user

from ..extensions import db
from ..models import User
from ..services.audit_service import log_action
from ..services.cash_service import CashService

bp = Blueprint("auth", __name__)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(email=request.form["email"].strip().lower()).one_or_none()
        if user and user.check_password(request.form["password"]):
            login_user(user)
            try:
                CashService().open_cash(user)
            except ValueError:
                pass
            log_action("auth.login", "Connexion")
            db.session.commit()
            return redirect(url_for("main.dashboard"))
        flash("Identifiants invalides.", "error")
    return render_template("auth/login.html")


@bp.route("/logout")
@login_required
def logout():
    log_action("auth.logout", "Deconnexion")
    db.session.commit()
    logout_user()
    return redirect(url_for("auth.login"))
