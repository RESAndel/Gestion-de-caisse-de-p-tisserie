from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..auth import roles_required
from ..models import Role, User
from ..services import UserService

bp = Blueprint("users", __name__, url_prefix="/utilisateurs")


@bp.route("/")
@roles_required(Role.ADMIN)
def index():
    users = User.query.order_by(User.nom.asc()).all()
    return render_template("users/index.html", users=users)


@bp.route("/nouveau", methods=["GET", "POST"])
@roles_required(Role.ADMIN)
def create():
    if request.method == "POST":
        try:
            UserService().create_user(
                request.form["nom"],
                request.form["email"],
                request.form["password"],
                request.form["role"],
                request.form.get("actif") == "on",
            )
            flash("Utilisateur cree.", "success")
            return redirect(url_for("users.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("users/form.html", user=None, roles=Role)


@bp.route("/<int:user_id>/modifier", methods=["GET", "POST"])
@roles_required(Role.ADMIN)
def edit(user_id):
    user = User.query.get_or_404(user_id)
    if request.method == "POST":
        try:
            UserService().update_user(
                user,
                request.form["nom"],
                request.form["email"],
                request.form["role"],
                request.form.get("actif") == "on",
                request.form.get("password") or None,
            )
            flash("Utilisateur modifie.", "success")
            return redirect(url_for("users.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("users/form.html", user=user, roles=Role)
