from datetime import date, datetime

from sqlalchemy.exc import SQLAlchemyError

from ..extensions import db
from ..models import (
    Decaissement,
    Encaissement,
    LigneVente,
    ModePaiement,
    Paiement,
    Produit,
    TypeDecaissement,
    Vente,
    VenteStatut,
)
from ..repositories import SaleRepository
from .audit_service import log_action
from .calculation_service import calculate_line_total, money
from .cash_service import CashService


class SaleService:
    def __init__(self, repository=None, cash_service=None):
        self.repository = repository or SaleRepository()
        self.cash_service = cash_service or CashService()

    def create_sale(self, user, items, payments, sale_day=None):
        if not items:
            raise ValueError("La vente doit contenir au moins un produit.")
        if not payments:
            raise ValueError("Au moins un paiement est obligatoire.")

        try:
            sale_day = sale_day or date.today()
            caisse = self.cash_service.open_cash(user, sale_day)
            sale_datetime = datetime.combine(sale_day, datetime.utcnow().time())
            sale_lines = []
            total = money(0)
            for item in items:
                produit = db.session.get(Produit, int(item["id_produit"]))
                if not produit or not produit.disponibilite:
                    raise ValueError("Produit indisponible ou introuvable.")
                quantity = int(item["quantite"])
                line_total = calculate_line_total(produit.prix_vente, quantity)
                total += line_total
                sale_lines.append((produit, quantity, money(produit.prix_vente), line_total))

            received_total = sum(money(payment["montant_recu"]) for payment in payments)
            if received_total < total:
                raise ValueError("Le total des paiements est insuffisant.")
            non_cash_received = sum(
                money(payment["montant_recu"]) for payment in payments if payment["mode"] != ModePaiement.ESPECES.value
            )
            if non_cash_received > total:
                raise ValueError("Le montant hors especes ne peut pas depasser le total de la vente.")
            cash_received = sum(
                money(payment["montant_recu"]) for payment in payments if payment["mode"] == ModePaiement.ESPECES.value
            )
            cash_needed = money(max(total - non_cash_received, money(0)))
            cash_change = money(max(cash_received - cash_needed, money(0)))
            encaissements, decaissements = self.cash_service.repository.totals(caisse.id_caisse)
            cash_in_drawer = money(caisse.solde_initial) + money(encaissements) - money(decaissements)
            if cash_change > cash_in_drawer:
                raise ValueError("Fonds insuffisants en caisse pour rendre la monnaie.")

            amount_to_apply = total

            vente = Vente(
                numero_ticket=self.repository.next_ticket_number(),
                date_vente=sale_datetime,
                total_vente=total,
                user_id=user.id,
                caisse_id=caisse.id_caisse,
            )
            db.session.add(vente)
            db.session.flush()

            for produit, quantity, unit_price, line_total in sale_lines:
                db.session.add(
                    LigneVente(
                        id_vente=vente.id_vente,
                        id_produit=produit.id_produit,
                        quantite=quantity,
                        prix_unitaire_snapshot=unit_price,
                        total_ligne=line_total,
                    )
                )

            remaining_cash_change = cash_change
            for payment in payments:
                received = money(payment["montant_recu"])
                applied = min(received, amount_to_apply)
                amount_to_apply -= applied
                rendered = money(0)
                if payment["mode"] == ModePaiement.ESPECES.value and remaining_cash_change > 0:
                    rendered = min(remaining_cash_change, received)
                    remaining_cash_change -= rendered
                db.session.add(
                    Paiement(
                        id_vente=vente.id_vente,
                        mode=ModePaiement(payment["mode"]),
                        montant_recu=received,
                        montant_applique=applied,
                        rendu_monnaie=rendered,
                    )
                )

            db.session.add(
                Encaissement(
                    date_encaissement=sale_datetime,
                    montant=total,
                    origine="vente",
                    id_vente=vente.id_vente,
                    caisse_id=caisse.id_caisse,
                    user_id=user.id,
                )
            )
            self.cash_service.refresh_balance(caisse)
            log_action("vente.creation", f"Ticket {vente.numero_ticket} total {total}", user.id)
            db.session.commit()
            return vente
        except (ValueError, SQLAlchemyError):
            db.session.rollback()
            raise

    def cancel_sale(self, user, vente, motif):
        if vente.statut == VenteStatut.ANNULEE:
            raise ValueError("Cette vente est deja annulee.")
        caisse = self.cash_service.require_open_cash(vente.date_vente.date())
        if caisse.id_caisse != vente.caisse_id:
            raise ValueError("La caisse de la vente n'est plus ouverte.")
        try:
            vente.statut = VenteStatut.ANNULEE
            vente.annulee_par_id = user.id
            vente.annulee_at = datetime.utcnow()
            vente.motif_annulation = motif.strip()
            db.session.add(
                Decaissement(
                    montant=vente.total_vente,
                    motif=f"Annulation ticket {vente.numero_ticket}: {motif.strip()}",
                    beneficiaire="Client",
                    type_decaissement=TypeDecaissement.ANNULATION,
                    id_vente=vente.id_vente,
                    caisse_id=vente.caisse_id,
                    user_id=user.id,
                )
            )
            self.cash_service.refresh_balance(caisse)
            log_action("vente.annulation", f"Ticket {vente.numero_ticket} total {vente.total_vente}", user.id)
            db.session.commit()
            return vente
        except (ValueError, SQLAlchemyError):
            db.session.rollback()
            raise
