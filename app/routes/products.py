from flask import Blueprint, flash, redirect, render_template, request, url_for

from ..auth import roles_required
from ..extensions import db
from ..models import Produit, Role
from ..repositories import ProductRepository
from ..services.calculation_service import money
from ..services import ProductService

bp = Blueprint("products", __name__, url_prefix="/produits")

PRESET_PRODUCTS = [
    {
        "category": "VIENNOISERIES",
        "items": [
            {"name": "petit croissant", "price": "1.50"},
            {"name": "grand croissant", "price": "3.00"},
            {"name": "pain au chocolat", "price": "2.50"},
            {"name": "pain au lait", "price": "2.00"},
            {"name": "pain suisse", "price": "3.50"},
            {"name": "brioche nature", "price": "2.50"},
            {"name": "brioche chocolat", "price": "3.00"},
            {"name": "palmier", "price": "2.50"},
            {"name": "chausson aux pommes", "price": "3.00"},
        ],
    },
    {
        "category": "PAINS ET BOULANGERIE",
        "items": [
            {"name": "baguette", "price": "1.50"},
            {"name": "baguette chocolat", "price": "2.00"},
            {"name": "batbout", "price": "1.00"},
            {"name": "pain complet", "price": "3.00"},
        ],
    },
    {
        "category": "PATISSERIES FRANCAISES",
        "items": [
            {"name": "mille-feuille", "price": "6.00"},
            {"name": "eclair chocolat", "price": "5.00"},
            {"name": "eclair cafe", "price": "5.00"},
            {"name": "religieuse", "price": "7.00"},
            {"name": "tartelette citron", "price": "6.00"},
            {"name": "tartelette fraise", "price": "7.00"},
            {"name": "flan patissier", "price": "5.00"},
            {"name": "cake marbre (part)", "price": "4.00"},
            {"name": "cake citron (part)", "price": "4.00"},
        ],
    },
    {
        "category": "GATEAUX ET DOUCEURS",
        "items": [
            {"name": "beignet sucre", "price": "2.00"},
            {"name": "donut chocolat", "price": "4.00"},
            {"name": "donut fraise", "price": "4.00"},
            {"name": "muffin chocolat", "price": "5.00"},
            {"name": "cupcake vanille", "price": "6.00"},
        ],
    },
    {
        "category": "BISCUITS ET SABLES",
        "items": [
            {"name": "sable confiture", "price": "1.50"},
            {"name": "sable chocolat", "price": "2.00"},
            {"name": "feqqas", "price": "1.50"},
        ],
    },
    {
        "category": "PATISSERIES MAROCAINES",
        "items": [
            {"name": "cornes de gazelle", "price": "3.50"},
            {"name": "chebakia", "price": "2.50"},
            {"name": "griwech", "price": "2.00"},
            {"name": "ghriba noix de coco", "price": "1.50"},
            {"name": "ghriba bahla", "price": "1.50"},
            {"name": "makrout", "price": "2.50"},
            {"name": "briouate amandes", "price": "3.00"},
            {"name": "baklava", "price": "4.00"},
        ],
    },
    {
        "category": "SPECIALITES MAROCAINES",
        "items": [
            {"name": "msemen nature", "price": "2.00"},
            {"name": "msemen farci", "price": "5.00"},
            {"name": "harcha", "price": "2.00"},
        ],
    },
]

KNOWN_CATEGORIES = [group["category"] for group in PRESET_PRODUCTS]


def all_categories(products):
    categories = list(KNOWN_CATEGORIES)
    for product in products:
        if product.categorie and product.categorie not in categories:
            categories.append(product.categorie)
    if "AUTRES" not in categories:
        categories.append("AUTRES")
    return categories


def grouped_products(products):
    grouped = {category: [] for category in all_categories(products)}
    for product in products:
        grouped.setdefault(product.categorie or "AUTRES", []).append(product)
    return [(category, grouped.get(category, [])) for category in grouped]


def ensure_preset_products_seeded():
    existing = {p.nom_produit: p for p in Produit.query.all()}
    changed = False
    for group in PRESET_PRODUCTS:
        category = group["category"]
        for item in group["items"]:
            name = item["name"]
            price = money(item["price"])
            product = existing.get(name)
            if product is None:
                db.session.add(
                    Produit(
                        nom_produit=name,
                        categorie=category,
                        prix_vente=price,
                        disponibilite=True,
                    )
                )
                changed = True
                continue
            if product.categorie != category:
                product.categorie = category
                changed = True
            if product.prix_vente != price:
                product.prix_vente = price
                changed = True
    if changed:
        db.session.commit()



@bp.route("/")
@roles_required(Role.ADMIN, Role.GERANT, Role.CAISSIER)
def index():
    ensure_preset_products_seeded()
    produits = ProductRepository().list(request.args.get("q"))
    return render_template("products/index.html", produits_by_category=grouped_products(produits))


@bp.route("/nouveau", methods=["GET", "POST"])
@roles_required(Role.ADMIN, Role.GERANT)
def create():
    selected_category = request.args.get("category", "AUTRES")
    categories = all_categories([])
    if selected_category not in categories:
        categories.append(selected_category)
    if request.method == "POST":
        selected_category = request.form.get("categorie", selected_category)
        try:
            ProductService().create_product(
                request.form["nom_produit"],
                request.form["prix_vente"],
                request.form.get("disponibilite") == "on",
                selected_category,
            )
            flash("Produit ajoute.", "success")
            return redirect(url_for("products.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template(
        "products/form.html",
        produit=None,
        preset_products=PRESET_PRODUCTS,
        categories=categories,
        selected_category=selected_category,
    )


@bp.route("/<int:product_id>/modifier", methods=["GET", "POST"])
@roles_required(Role.ADMIN, Role.GERANT)
def edit(product_id):
    produit = ProductRepository().get(product_id)
    if request.method == "POST":
        try:
            ProductService().update_product(
                produit,
                request.form["nom_produit"],
                request.form["prix_vente"],
                request.form.get("disponibilite") == "on",
                request.form.get("categorie", "AUTRES"),
            )
            flash("Produit modifie.", "success")
            return redirect(url_for("products.index"))
        except ValueError as exc:
            flash(str(exc), "error")
    return render_template(
        "products/form.html",
        produit=produit,
        preset_products=PRESET_PRODUCTS,
        categories=all_categories([produit]),
        selected_category=produit.categorie or "AUTRES",
    )


@bp.route("/<int:product_id>/supprimer", methods=["POST"])
@roles_required(Role.ADMIN, Role.GERANT)
def delete(product_id):
    produit = ProductRepository().get(product_id)
    try:
        ProductService().delete_product(produit)
        flash("Produit supprime.", "success")
    except ValueError as exc:
        flash(str(exc), "error")
    return redirect(url_for("products.index"))
