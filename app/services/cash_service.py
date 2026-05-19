from datetime import date, datetime, timedelta

from ..extensions import db
from ..models import Caisse, CaisseStatut, Decaissement, Encaissement, TypeDecaissement
from ..repositories import CashRepository
from .audit_service import log_action
from .calculation_service import money


class CashService:
    def __init__(self, repository=None):
        self.repository = repository or CashRepository()

    def open_cash(self, user, day=None, solde_initial=None):
        day = day or date.today()
        existing = self.repository.get_for_date(day)
        if existing:
            if existing.statut == CaisseStatut.CLOTUREE:
                raise ValueError("La caisse de cette date est deja cloturee.")
            return existing
        if solde_initial is None:
            latest = self.repository.latest_closed_before(day)
            solde_initial = latest.solde_final if latest else 0
        caisse = Caisse(date=day, solde_initial=money(solde_initial), ouverte_par_id=user.id)
        caisse.solde_final = money(solde_initial)
        db.session.add(caisse)
        log_action("caisse.ouverture", f"Caisse du {day}", user.id)
        db.session.commit()
        return caisse

    def require_open_cash(self, day=None):
        caisse = self.repository.get_open_for_date(day or date.today())
        if not caisse:
            raise ValueError("Aucune caisse ouverte pour cette date.")
        return caisse

    def create_expense(self, user, montant, motif, beneficiaire, day=None):
        caisse = self.require_open_cash(day)
        expense_day = day or date.today()
        amount = money(montant)
        current_balance = self.refresh_balance(caisse)
        if amount > current_balance:
            raise ValueError("Montant invalide: impossible de decaisser plus que le solde actuel.")
        decaissement = Decaissement(
            date_decaissement=datetime.combine(expense_day, datetime.utcnow().time()),
            montant=amount,
            motif=motif.strip(),
            beneficiaire=beneficiaire.strip(),
            type_decaissement=TypeDecaissement.DEPENSE,
            caisse_id=caisse.id_caisse,
            user_id=user.id,
        )
        db.session.add(decaissement)
        self.refresh_balance(caisse)
        log_action("caisse.decaissement", f"{decaissement.montant} - {decaissement.motif}", user.id)
        db.session.commit()
        return decaissement

    def add_funds(self, user, montant, origine="Ajout de fonds", day=None):
        caisse = self.require_open_cash(day)
        value = money(montant)
        if value <= 0:
            raise ValueError("Le montant ajoute doit etre superieur a 0.")
        encaissement = Encaissement(
            montant=value,
            origine=(origine or "Ajout de fonds").strip(),
            caisse_id=caisse.id_caisse,
            user_id=user.id,
        )
        db.session.add(encaissement)
        self.refresh_balance(caisse)
        log_action("caisse.ajout_fonds", f"{encaissement.montant} - {encaissement.origine}", user.id)
        db.session.commit()
        return encaissement

    def refresh_balance(self, caisse):
        encaissements, decaissements = self.repository.totals(caisse.id_caisse)
        caisse.solde_final = money(caisse.solde_initial) + money(encaissements) - money(decaissements)
        return caisse.solde_final

    def close_cash(self, user, caisse):
        if caisse.statut == CaisseStatut.CLOTUREE:
            raise ValueError("Cette caisse est deja cloturee.")
        self.refresh_balance(caisse)
        caisse.statut = CaisseStatut.CLOTUREE
        caisse.cloturee_par_id = user.id
        caisse.closed_at = datetime.utcnow()
        log_action("caisse.cloture", f"Caisse #{caisse.id_caisse} solde final {caisse.solde_final}", user.id)
        next_day = caisse.date + timedelta(days=1)
        if not self.repository.get_for_date(next_day):
            db.session.add(Caisse(date=next_day, solde_initial=caisse.solde_final, ouverte_par_id=user.id))
        db.session.commit()
        return caisse

    def reopen_cash(self, user, caisse):
        if caisse.statut == CaisseStatut.OUVERTE:
            return caisse
        caisse.statut = CaisseStatut.OUVERTE
        caisse.cloturee_par_id = None
        caisse.closed_at = None
        # Continue from latest known balance when reopening.
        caisse.solde_initial = money(caisse.solde_final or caisse.solde_initial or 0)
        self.refresh_balance(caisse)
        log_action("caisse.reouverture", f"Caisse #{caisse.id_caisse} reouverte", user.id)
        db.session.commit()
        return caisse
