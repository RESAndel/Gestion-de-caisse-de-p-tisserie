from datetime import date

from sqlalchemy import func

from ..models import Caisse, CaisseStatut, Decaissement, Encaissement


class CashRepository:
    def get_for_date(self, day=None):
        return Caisse.query.filter_by(date=day or date.today()).one_or_none()

    def get_open_for_date(self, day=None):
        return Caisse.query.filter_by(date=day or date.today(), statut=CaisseStatut.OUVERTE).one_or_none()

    def latest_closed_before(self, day):
        return (
            Caisse.query.filter(Caisse.date < day, Caisse.statut == CaisseStatut.CLOTUREE)
            .order_by(Caisse.date.desc())
            .first()
        )

    def totals(self, caisse_id):
        encaissements = (
            Encaissement.query.with_entities(func.coalesce(func.sum(Encaissement.montant), 0))
            .filter_by(caisse_id=caisse_id)
            .scalar()
        )
        decaissements = (
            Decaissement.query.with_entities(func.coalesce(func.sum(Decaissement.montant), 0))
            .filter_by(caisse_id=caisse_id)
            .scalar()
        )
        return encaissements, decaissements
