# Gestion de Caisse Patisserie

Application Flask/Jinja pour gerer une caisse de patisserie avec RBAC, ventes atomiques, paiements mixtes, decaissements, cloture journaliere et rapports.

## Lancement

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
flask --app run.py init-db
flask --app run.py seed-admin
flask --app run.py run
```

Compte admin initial:

- Email: `admin@patisserie.local`
- Mot de passe: `admin123`

Changez ce mot de passe apres le premier lancement.

## Tests

```powershell
pytest
```

## Backups

Un backup SQLite chiffre est cree automatiquement une fois par jour dans `instance/backups`.
La cle vient de `BACKUP_KEY` si elle est definie, sinon l'application cree `instance/backup.key`.
Un backup manuel est disponible:

```powershell
flask --app run.py backup-db
```

## Architecture

- UI: `app/routes`, `app/templates`
- Services metier: `app/services`
- Repository: `app/repositories`
- DB/modeles: `app/models.py`

L'ERD complet est documente dans `docs/ERD.md`.
