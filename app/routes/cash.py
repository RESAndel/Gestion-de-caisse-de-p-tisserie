from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..auth import roles_required
from ..extensions import db
from ..models import Role, User
from ..repositories import CashRepository
from ..services import CashService, ReportService

bp = Blueprint("cash", __name__, url_prefix="/caisse")


@bp.route("/", methods=["GET", "POST"])
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def index():
    service = CashService()
    if request.method == "POST":
        try:
            service.open_cash(current_user, date.today(), request.form.get("solde_initial") or None)
            flash("Caisse ouverte.", "success")
            return redirect(url_for("cash.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    caisse = CashRepository().get_for_date(date.today())
    totals = CashRepository().totals(caisse.id_caisse) if caisse else None
    if caisse:
        CashService().refresh_balance(caisse)
        totals = CashRepository().totals(caisse.id_caisse)
        db.session.commit()
    return render_template("cash/index.html", caisse=caisse, totals=totals)


@bp.route("/toggle", methods=["POST"])
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def toggle():
    service = CashService()
    caisse = CashRepository().get_for_date(date.today())
    if caisse and caisse.statut.value == "ouverte":
        if current_user.role.value not in ["admin", "gerant"]:
            flash("Seuls admin/gerant peuvent cloturer la caisse.", "error")
            return redirect(url_for("cash.index"))
        try:
            service.close_cash(current_user, caisse)
            ReportService().generate_for_cash(caisse)
            flash("Caisse cloturee et rapport genere.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("cash.index"))

    if caisse and caisse.statut.value == "cloturee":
        try:
            service.reopen_cash(current_user, caisse)
            flash("Caisse reouverte.", "success")
        except ValueError as exc:
            flash(str(exc), "error")
        return redirect(url_for("cash.index"))

    try:
        service.open_cash(current_user, date.today(), request.form.get("solde_initial") or None)
        flash("Caisse ouverte.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("cash.index"))


@bp.route("/ajouter-fonds", methods=["POST"])
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def add_funds():
    try:
        CashService().add_funds(
            current_user,
            request.form["montant"],
            request.form.get("origine") or "Ajout de fonds",
        )
        flash("Fonds ajoutes a la caisse.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("cash.index"))


@bp.route("/decaissements", methods=["GET", "POST"])
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def expenses():
    caisse = CashRepository().get_for_date(date.today())
    totals = None
    if caisse:
        CashService().refresh_balance(caisse)
        totals = CashRepository().totals(caisse.id_caisse)
        db.session.commit()
    expense_date_value = request.form.get("date_decaissement") if request.method == "POST" else date.today().isoformat()
    if request.method == "POST":
        try:
            expense_day = datetime.strptime(request.form["date_decaissement"], "%Y-%m-%d").date()
            admin_password = request.form["admin_password"]
            admin_user = User.query.filter_by(role=Role.ADMIN, actif=True).all()
            if not any(user.check_password(admin_password) for user in admin_user):
                raise ValueError("Mot de passe admin invalide.")
            CashService().create_expense(
                current_user,
                request.form["montant"],
                request.form["motif"],
                "Validation admin",
                day=expense_day,
            )
            flash("Depense enregistree.", "success")
            return redirect(url_for("cash.expenses"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("cash/expenses.html", expense_date_value=expense_date_value, caisse=caisse, totals=totals)
