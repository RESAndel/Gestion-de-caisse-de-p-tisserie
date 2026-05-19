from ..models import RapportJournalier


class ReportRepository:
    def list(self):
        return RapportJournalier.query.order_by(RapportJournalier.date.desc()).all()

    def get_by_date(self, day):
        return RapportJournalier.query.filter_by(date=day).one_or_none()
