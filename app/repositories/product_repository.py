from .utils import apply_search
from ..models import Produit


class ProductRepository:
    def list(self, search=None, include_unavailable=True):
        query = Produit.query.order_by(Produit.categorie.asc(), Produit.nom_produit.asc())
        if not include_unavailable:
            query = query.filter_by(disponibilite=True)
        return apply_search(query, Produit.nom_produit, search).all()

    def get(self, product_id):
        return Produit.query.get_or_404(product_id)

    def create(self, nom, prix, disponibilite=True, categorie="AUTRES"):
        produit = Produit(nom_produit=nom, prix_vente=prix, disponibilite=disponibilite, categorie=categorie)
        return produit
