from flask import Flask
from flask_login import LoginManager

from config import Config
from app.models import User, db


login_manager = LoginManager()
login_manager.login_view = "main.login"
login_manager.login_message = "Для доступа к системе необходимо выполнить вход."
login_manager.login_message_category = "warning"


@login_manager.user_loader
def load_user(user_id: str):
    return User.query.get(int(user_id))


def create_app():
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    from app.routes import bp
    app.register_blueprint(bp)

    with app.app_context():
        db.create_all()

    return app