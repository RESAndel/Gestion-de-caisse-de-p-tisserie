from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from ..extensions import db
from ..repositories import ProductRepository
from .audit_service import log_action
from .calculation_service import money


class ProductService:
    def __init__(self, repository=None):
        self.repository = repository or ProductRepository()

    def create_product(self, nom, prix, disponibilite=True, categorie="AUTRES"):
        if not nom.strip():
            raise ValueError("Le nom du produit est obligatoire.")
        if not categorie or not str(categorie).strip():
            raise ValueError("La categorie du produit est obligatoire.")
        if Decimal(str(prix)) < 0:
            raise ValueError("Le prix doit etre positif.")
        produit = self.repository.create(nom.strip(), money(prix), disponibilite, str(categorie).strip())
        db.session.add(produit)
        log_action("produit.creation", f"Produit: {produit.nom_produit}")
        db.session.commit()
        return produit

    def update_product(self, produit, nom, prix, disponibilite, categorie):
        if not categorie or not str(categorie).strip():
            raise ValueError("La categorie du produit est obligatoire.")
        produit.nom_produit = nom.strip()
        produit.categorie = str(categorie).strip()
        produit.prix_vente = money(prix)
        produit.disponibilite = bool(disponibilite)
        log_action("produit.modification", f"Produit #{produit.id_produit}")
        db.session.commit()
        return produit

    def delete_product(self, produit):
        nom = produit.nom_produit
        db.session.delete(produit)
        try:
            log_action("produit.suppression", f"Produit #{produit.id_produit} ({nom})")
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise ValueError("Suppression impossible: ce produit est deja utilise dans des ventes.") from exc
