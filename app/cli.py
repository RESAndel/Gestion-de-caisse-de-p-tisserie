import click

from .extensions import db
from .models import Role, User
from .bootstrap import ensure_database_ready
from .services.backup_service import create_encrypted_backup


def register_commands(app):
    @app.cli.command("init-db")
    def init_db():
        ensure_database_ready()
        click.echo("Base de donnees initialisee.")

    @app.cli.command("seed-admin")
    def seed_admin():
        db.create_all()
        user = User.query.filter_by(email="admin@patisserie.local").one_or_none()
        if user:
            click.echo("Admin existe deja.")
            return
        user = User(nom="Administrateur", email="admin@patisserie.local", role=Role.ADMIN)
        user.set_password("admin123")
        db.session.add(user)
        db.session.commit()
        click.echo("Admin cree: admin@patisserie.local / admin123")

    @app.cli.command("backup-db")
    def backup_db():
        path = create_encrypted_backup()
        if not path:
            raise click.ClickException("Backup local implemente pour SQLite avec base existante.")
        click.echo(f"Backup chiffre: {path}")
