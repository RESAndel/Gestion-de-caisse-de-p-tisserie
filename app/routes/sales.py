from datetime import date, datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user

from ..auth import roles_required
from ..models import ModePaiement, Role
from ..repositories import ProductRepository, SaleRepository
from ..services import SaleService

bp = Blueprint("sales", __name__, url_prefix="/ventes")


@bp.route("/")
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def index():
    ventes = SaleRepository().list_recent()
    return render_template("sales/index.html", ventes=ventes)


@bp.route("/nouvelle", methods=["GET", "POST"])
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def create():
    produits = ProductRepository().list(include_unavailable=False)
    sale_date_value = request.form.get("date_vente") if request.method == "POST" else date.today().isoformat()
    if request.method == "POST":
        items = []
        for product_id, qty in zip(request.form.getlist("id_produit"), request.form.getlist("quantite")):
            if product_id and qty:
                items.append({"id_produit": product_id, "quantite": qty})
        payments = []
        for mode, amount in zip(request.form.getlist("mode"), request.form.getlist("montant_recu")):
            if mode and amount:
                payments.append({"mode": mode, "montant_recu": amount})
        try:
            sale_day = datetime.strptime(request.form["date_vente"], "%Y-%m-%d").date()
            vente = SaleService().create_sale(current_user, items, payments, sale_day=sale_day)
            flash(f"Vente enregistree. Ticket {vente.numero_ticket}.", "success")
            return redirect(url_for("sales.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template("sales/form.html", produits=produits, modes=ModePaiement, sale_date_value=sale_date_value)


@bp.route("/<int:sale_id>/annuler", methods=["POST"])
@roles_required(Role.ADMIN, Role.GERANT)
def cancel(sale_id):
    vente = SaleRepository().get(sale_id)
    try:
        SaleService().cancel_sale(current_user, vente, request.form["motif"])
        flash("Vente annulee avec decaissement correctif.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("sales.index"))
