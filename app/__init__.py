import os

from flask import Flask, session
from flask_login import current_user

from config import Config
from .extensions import db, login_manager


def create_app(config_object=Config):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(config_object)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Veuillez vous connecter."

    from .models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    @app.before_request
    def refresh_session_timeout():
        session.permanent = True
        if not app.config.get("TESTING"):
            from .services.backup_service import daily_backup_if_needed

            daily_backup_if_needed()

    from .routes.auth import bp as auth_bp
    from .routes.main import bp as main_bp
    from .routes.products import bp as products_bp
    from .routes.sales import bp as sales_bp
    from .routes.cash import bp as cash_bp
    from .routes.reports import bp as reports_bp
    from .routes.users import bp as users_bp
    from .cli import register_commands

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(sales_bp)
    app.register_blueprint(cash_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(users_bp)
    register_commands(app)

    with app.app_context():
        from .bootstrap import ensure_database_ready

        ensure_database_ready()

    @app.context_processor
    def inject_user():
        return {"current_user": current_user}

    return app
