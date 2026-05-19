from sqlalchemy import inspect

from .extensions import db
from .models import Role, User


def ensure_database_ready():
    db.create_all()
    _ensure_product_category_column()
    if User.query.count() == 0:
        admin = User(nom="Administrateur", email="admin@patisserie.local", role=Role.ADMIN)
        admin.set_password("admin123")
        db.session.add(admin)
        db.session.commit()


def _ensure_product_category_column():
    inspector = inspect(db.engine)
    columns = {column["name"] for column in inspector.get_columns("produit")}
    if "categorie" in columns:
        return
    with db.engine.begin() as conn:
        conn.exec_driver_sql("ALTER TABLE produit ADD COLUMN categorie VARCHAR(120)")
        conn.exec_driver_sql("UPDATE produit SET categorie = 'AUTRES' WHERE categorie IS NULL OR categorie = ''")
