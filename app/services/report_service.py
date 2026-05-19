import json
from datetime import date
from decimal import Decimal

from sqlalchemy import func

from ..extensions import db
from ..models import Caisse, Decaissement, Encaissement, RapportJournalier, Vente, VenteStatut
from ..repositories import CashRepository, SaleRepository
from .calculation_service import money


class ReportService:
    def __init__(self, cash_repository=None, sale_repository=None):
        self.cash_repository = cash_repository or CashRepository()
        self.sale_repository = sale_repository or SaleRepository()

    def generate_for_cash(self, caisse):
        encaissements, decaissements = self.cash_repository.totals(caisse.id_caisse)
        valid_sales = Vente.query.filter_by(caisse_id=caisse.id_caisse, statut=VenteStatut.VALIDEE)
        all_sales_count = Vente.query.filter_by(caisse_id=caisse.id_caisse).count()
        valid_sales_count = valid_sales.count()
        canceled_count = Vente.query.filter_by(caisse_id=caisse.id_caisse, statut=VenteStatut.ANNULEE).count()
        total_ventes = valid_sales.with_entities(func.coalesce(func.sum(Vente.total_vente), 0)).scalar()
        panier_moyen = money(Decimal(total_ventes) / valid_sales_count) if valid_sales_count else money(0)
        taux_annulation = money((Decimal(canceled_count) / all_sales_count) * 100) if all_sales_count else money(0)
        solde_final = caisse.solde_final
        if solde_final is None:
            solde_final = money(caisse.solde_initial) + money(encaissements) - money(decaissements)

        top_produits = [
            {"produit": row.nom_produit, "quantite": int(row.quantite), "total": float(row.total)}
            for row in self.sale_repository.product_sales_for_caisse(caisse.id_caisse)
        ]
        paiements = self.sale_repository.payment_breakdown_for_caisse(caisse.id_caisse)

        rapport = RapportJournalier.query.filter_by(date=caisse.date).one_or_none()
        if not rapport:
            rapport = RapportJournalier(date=caisse.date, caisse_id=caisse.id_caisse)
            db.session.add(rapport)
        rapport.total_ventes = money(total_ventes)
        rapport.total_encaissements = money(encaissements)
        rapport.total_decaissements = money(decaissements)
        rapport.solde_initial = money(caisse.solde_initial)
        rapport.solde_final = money(solde_final)
        rapport.panier_moyen = panier_moyen
        rapport.taux_annulation = taux_annulation
        rapport.top_produits_json = json.dumps(top_produits)
        rapport.paiements_json = json.dumps(paiements)
        db.session.commit()
        return rapport

    def dashboard_metrics(self):
        current_cash = self.cash_repository.get_for_date(date.today())
        if not current_cash:
            current_cash = Caisse.query.order_by(Caisse.date.desc()).first()
        if not current_cash:
            return None
        encaissements, decaissements = self.cash_repository.totals(current_cash.id_caisse)

        recent_days = Caisse.query.order_by(Caisse.date.desc()).limit(7).all()
        recent_days = list(reversed(recent_days))
        labels = []
        ventes_series = []
        annulations_series = []
        for caisse in recent_days:
            labels.append(caisse.date.strftime("%d/%m"))
            ventes_series.append(Vente.query.filter_by(caisse_id=caisse.id_caisse, statut=VenteStatut.VALIDEE).count())
            annulations_series.append(Vente.query.filter_by(caisse_id=caisse.id_caisse, statut=VenteStatut.ANNULEE).count())

        payment_breakdown = self.sale_repository.payment_breakdown_for_caisse(current_cash.id_caisse)
        solde_courant = current_cash.solde_final
        if solde_courant is None:
            solde_courant = money(current_cash.solde_initial) + money(encaissements) - money(decaissements)
        return {
            "caisse": current_cash,
            "encaissements": money(encaissements),
            "decaissements": money(decaissements),
            "solde_courant": money(solde_courant),
            "ventes_count": Vente.query.filter_by(caisse_id=current_cash.id_caisse, statut=VenteStatut.VALIDEE).count(),
            "annulations_count": Vente.query.filter_by(caisse_id=current_cash.id_caisse, statut=VenteStatut.ANNULEE).count(),
            "chart_labels": labels,
            "chart_ventes": ventes_series,
            "chart_annulations": annulations_series,
            "payment_labels": list(payment_breakdown.keys()),
            "payment_values": [float(value) for value in payment_breakdown.values()],
        }
