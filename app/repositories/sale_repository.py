from sqlalchemy import func

from ..models import LigneVente, ModePaiement, Paiement, Produit, Vente, VenteStatut


class SaleRepository:
    def next_ticket_number(self):
        current = Vente.query.with_entities(func.coalesce(func.max(Vente.numero_ticket), 0)).scalar()
        return int(current) + 1

    def list_recent(self, limit=50):
        return Vente.query.order_by(Vente.date_vente.desc()).limit(limit).all()

    def get(self, sale_id):
        return Vente.query.get_or_404(sale_id)

    def product_sales_for_caisse(self, caisse_id):
        return (
            LigneVente.query.join(Vente)
            .join(Produit)
            .with_entities(
                Produit.nom_produit,
                func.sum(LigneVente.quantite).label("quantite"),
                func.sum(LigneVente.total_ligne).label("total"),
            )
            .filter(Vente.caisse_id == caisse_id, Vente.statut == VenteStatut.VALIDEE)
            .group_by(Produit.nom_produit)
            .order_by(func.sum(LigneVente.quantite).desc())
            .limit(5)
            .all()
        )

    def payment_breakdown_for_caisse(self, caisse_id):
        rows = (
            Paiement.query.join(Vente)
            .with_entities(Paiement.mode, func.sum(Paiement.montant_applique))
            .filter(Vente.caisse_id == caisse_id, Vente.statut == VenteStatut.VALIDEE)
            .group_by(Paiement.mode)
            .all()
        )
        return {mode.value if isinstance(mode, ModePaiement) else str(mode): float(total) for mode, total in rows}
