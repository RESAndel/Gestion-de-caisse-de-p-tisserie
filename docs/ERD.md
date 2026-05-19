# ERD - Gestion de Caisse Patisserie

## Tables

### user
- id: Integer PK
- nom: String(120), not null
- email: String(255), unique, not null
- password_hash: String(255), not null
- role: Enum(admin, gerant, caissier), not null
- actif: Boolean, default true
- created_at: DateTime

### action_log
- id: Integer PK
- user_id: Integer FK user.id, nullable
- action: String(120), not null
- details: Text
- timestamp: DateTime, not null

### produit
- id_produit: Integer PK
- nom_produit: String(160), unique, not null
- prix_vente: Numeric(12,2), not null
- disponibilite: Boolean, default true
- created_at: DateTime
- updated_at: DateTime

### vente
- id_vente: Integer PK
- numero_ticket: Integer, unique, sequential, not null
- date_vente: DateTime, not null
- total_vente: Numeric(12,2), not null
- statut: Enum(validee, annulee), not null
- user_id: Integer FK user.id, not null
- caisse_id: Integer FK caisse.id_caisse, not null
- annulee_par_id: Integer FK user.id, nullable
- annulee_at: DateTime, nullable
- motif_annulation: Text

### ligne_vente
- id_ligne: Integer PK
- id_vente: Integer FK vente.id_vente, not null
- id_produit: Integer FK produit.id_produit, not null
- quantite: Integer, not null
- prix_unitaire_snapshot: Numeric(12,2), not null
- total_ligne: Numeric(12,2), not null

`prix_unitaire_snapshot` conserve le prix au moment de la vente. Le total historique ne depend donc jamais du prix courant du produit.

### paiement
- id_paiement: Integer PK
- id_vente: Integer FK vente.id_vente, not null
- mode: Enum(especes, carte, mobile, cheque), not null
- montant_recu: Numeric(12,2), not null
- montant_applique: Numeric(12,2), not null
- rendu_monnaie: Numeric(12,2), not null
- created_at: DateTime

La table est separee de `vente` pour supporter le paiement mixte.

### encaissement
- id_encaissement: Integer PK
- date_encaissement: DateTime, not null
- montant: Numeric(12,2), not null
- origine: String(120), not null
- id_vente: Integer FK vente.id_vente, nullable
- caisse_id: Integer FK caisse.id_caisse, not null
- user_id: Integer FK user.id, not null

### decaissement
- id_decaissement: Integer PK
- date_decaissement: DateTime, not null
- montant: Numeric(12,2), not null
- motif: Text, not null
- beneficiaire: String(160), not null
- type_decaissement: Enum(depense, annulation), not null
- id_vente: Integer FK vente.id_vente, nullable
- caisse_id: Integer FK caisse.id_caisse, not null
- user_id: Integer FK user.id, not null

### caisse
- id_caisse: Integer PK
- date: Date, unique, not null
- solde_initial: Numeric(12,2), not null
- solde_final: Numeric(12,2), nullable
- statut: Enum(ouverte, cloturee), not null
- ouverte_par_id: Integer FK user.id, nullable
- cloturee_par_id: Integer FK user.id, nullable
- opened_at: DateTime
- closed_at: DateTime

### rapport_journalier
- id_rapport: Integer PK
- date: Date, unique, not null
- total_ventes: Numeric(12,2), not null
- total_encaissements: Numeric(12,2), not null
- total_decaissements: Numeric(12,2), not null
- solde_initial: Numeric(12,2), not null
- solde_final: Numeric(12,2), not null
- panier_moyen: Numeric(12,2), not null
- taux_annulation: Numeric(5,2), not null
- top_produits_json: Text, not null
- paiements_json: Text, not null
- caisse_id: Integer FK caisse.id_caisse, not null
- created_at: DateTime

## Relations

- user 1-N vente
- user 1-N action_log
- caisse 1-N vente
- caisse 1-N encaissement
- caisse 1-N decaissement
- vente 1-N ligne_vente
- vente 1-N paiement
- vente 0-1 encaissement
- vente 0-N decaissement correctif d'annulation
- produit 1-N ligne_vente
- caisse 1-1 rapport_journalier

## Regles transactionnelles

- Une vente validee est creee dans une transaction atomique: `vente`, `ligne_vente`, `paiement`, `encaissement`, `action_log`.
- Le rendu monnaie est calcule cote serveur.
- Une annulation ne supprime pas la vente: elle marque la vente comme annulee et cree un `decaissement` correctif trace.
- Une caisse cloturee bloque les nouvelles ventes, encaissements et decaissements sur cette date.
- La cloture calcule le solde final et reporte ce montant comme solde initial du lendemain.
