import os
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()


def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'used-car-mall-secret-key-2024'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(
        os.path.abspath(os.path.dirname(os.path.dirname(__file__))), 'instance', 'cars.db'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = os.path.join(
        os.path.abspath(os.path.dirname(os.path.dirname(__file__))), 'app', 'static', 'uploads'
    )
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(os.path.abspath(os.path.dirname(os.path.dirname(__file__))), 'instance'), exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'admin.login'

    from .models import Admin, User
    from .routes import main_bp
    from .admin_routes import admin_bp
    from .api_routes import api_bp

    @login_manager.user_loader
    def load_user(user_id_str):
        if ':' in user_id_str:
            user_type, user_id = user_id_str.split(':', 1)
            user_id = int(user_id)
            if user_type == 'admin':
                return Admin.query.get(user_id)
            elif user_type == 'user':
                return User.query.get(user_id)
        return None

    app.register_blueprint(main_bp)
    app.register_blueprint(admin_bp, url_prefix='/admin')
    app.register_blueprint(api_bp)

    return app
