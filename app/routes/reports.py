import csv
from io import StringIO

from flask import Blueprint, Response, render_template

from ..auth import roles_required
from ..models import Role
from ..repositories import ReportRepository

bp = Blueprint("reports", __name__, url_prefix="/rapports")


@bp.route("/")
@roles_required(Role.ADMIN, Role.GERANT)
def index():
    rapports = ReportRepository().list()
    return render_template("reports/index.html", rapports=rapports)


@bp.route("/export.csv")
@roles_required(Role.ADMIN, Role.GERANT)
def export_csv():
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["date", "total_ventes", "encaissements", "decaissements", "solde_final", "panier_moyen"])
    for rapport in ReportRepository().list():
        writer.writerow(
            [
                rapport.date,
                rapport.total_ventes,
                rapport.total_encaissements,
                rapport.total_decaissements,
                rapport.solde_final,
                rapport.panier_moyen,
            ]
        )
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=rapports_journaliers.csv"},
    )
