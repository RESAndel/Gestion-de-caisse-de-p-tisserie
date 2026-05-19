from datetime import datetime
from enum import Enum

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


class Role(str, Enum):
    ADMIN = "admin"
    GERANT = "gerant"
    CAISSIER = "caissier"


class VenteStatut(str, Enum):
    VALIDEE = "validee"
    ANNULEE = "annulee"


class CaisseStatut(str, Enum):
    OUVERTE = "ouverte"
    CLOTUREE = "cloturee"


class ModePaiement(str, Enum):
    ESPECES = "especes"
    CARTE = "carte"
    MOBILE = "mobile"
    CHEQUE = "cheque"


class TypeDecaissement(str, Enum):
    DEPENSE = "depense"
    ANNULATION = "annulation"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nom = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum(Role), nullable=False, default=Role.CAISSIER)
    actif = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_active(self):
        return self.actif


class ActionLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True)
    action = db.Column(db.String(120), nullable=False)
    details = db.Column(db.Text)
    timestamp = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    user = db.relationship("User")


class Produit(db.Model):
    id_produit = db.Column(db.Integer, primary_key=True)
    nom_produit = db.Column(db.String(160), unique=True, nullable=False)
    categorie = db.Column(db.String(120), nullable=False, default="AUTRES")
    prix_vente = db.Column(db.Numeric(12, 2), nullable=False)
    disponibilite = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)


class Caisse(db.Model):
    id_caisse = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, unique=True, nullable=False, index=True)
    solde_initial = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    solde_final = db.Column(db.Numeric(12, 2))
    statut = db.Column(db.Enum(CaisseStatut), nullable=False, default=CaisseStatut.OUVERTE)
    ouverte_par_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    cloturee_par_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    opened_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    closed_at = db.Column(db.DateTime)


class Vente(db.Model):
    id_vente = db.Column(db.Integer, primary_key=True)
    numero_ticket = db.Column(db.Integer, unique=True, nullable=False, index=True)
    date_vente = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, index=True)
    total_vente = db.Column(db.Numeric(12, 2), nullable=False)
    statut = db.Column(db.Enum(VenteStatut), nullable=False, default=VenteStatut.VALIDEE)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    caisse_id = db.Column(db.Integer, db.ForeignKey("caisse.id_caisse"), nullable=False)
    annulee_par_id = db.Column(db.Integer, db.ForeignKey("user.id"))
    annulee_at = db.Column(db.DateTime)
    motif_annulation = db.Column(db.Text)
    user = db.relationship("User", foreign_keys=[user_id])
    lignes = db.relationship("LigneVente", back_populates="vente", cascade="all, delete-orphan")
    paiements = db.relationship("Paiement", back_populates="vente", cascade="all, delete-orphan")


class LigneVente(db.Model):
    id_ligne = db.Column(db.Integer, primary_key=True)
    id_vente = db.Column(db.Integer, db.ForeignKey("vente.id_vente"), nullable=False)
    id_produit = db.Column(db.Integer, db.ForeignKey("produit.id_produit"), nullable=False)
    quantite = db.Column(db.Integer, nullable=False)
    prix_unitaire_snapshot = db.Column(db.Numeric(12, 2), nullable=False)
    total_ligne = db.Column(db.Numeric(12, 2), nullable=False)
    vente = db.relationship("Vente", back_populates="lignes")
    produit = db.relationship("Produit")


class Paiement(db.Model):
    id_paiement = db.Column(db.Integer, primary_key=True)
    id_vente = db.Column(db.Integer, db.ForeignKey("vente.id_vente"), nullable=False)
    mode = db.Column(db.Enum(ModePaiement), nullable=False)
    montant_recu = db.Column(db.Numeric(12, 2), nullable=False)
    montant_applique = db.Column(db.Numeric(12, 2), nullable=False)
    rendu_monnaie = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    vente = db.relationship("Vente", back_populates="paiements")


class Encaissement(db.Model):
    id_encaissement = db.Column(db.Integer, primary_key=True)
    date_encaissement = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    montant = db.Column(db.Numeric(12, 2), nullable=False)
    origine = db.Column(db.String(120), nullable=False)
    id_vente = db.Column(db.Integer, db.ForeignKey("vente.id_vente"))
    caisse_id = db.Column(db.Integer, db.ForeignKey("caisse.id_caisse"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    vente = db.relationship("Vente")


class Decaissement(db.Model):
    id_decaissement = db.Column(db.Integer, primary_key=True)
    date_decaissement = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    montant = db.Column(db.Numeric(12, 2), nullable=False)
    motif = db.Column(db.Text, nullable=False)
    beneficiaire = db.Column(db.String(160), nullable=False)
    type_decaissement = db.Column(db.Enum(TypeDecaissement), nullable=False, default=TypeDecaissement.DEPENSE)
    id_vente = db.Column(db.Integer, db.ForeignKey("vente.id_vente"))
    caisse_id = db.Column(db.Integer, db.ForeignKey("caisse.id_caisse"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)


class RapportJournalier(db.Model):
    id_rapport = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, unique=True, nullable=False, index=True)
    total_ventes = db.Column(db.Numeric(12, 2), nullable=False)
    total_encaissements = db.Column(db.Numeric(12, 2), nullable=False)
    total_decaissements = db.Column(db.Numeric(12, 2), nullable=False)
    solde_initial = db.Column(db.Numeric(12, 2), nullable=False)
    solde_final = db.Column(db.Numeric(12, 2), nullable=False)
    panier_moyen = db.Column(db.Numeric(12, 2), nullable=False)
    taux_annulation = db.Column(db.Numeric(5, 2), nullable=False)
    top_produits_json = db.Column(db.Text, nullable=False, default="[]")
    paiements_json = db.Column(db.Text, nullable=False, default="{}")
    caisse_id = db.Column(db.Integer, db.ForeignKey("caisse.id_caisse"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
