import os
import markdown
from dotenv import load_dotenv
from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_migrate import Migrate
# Load environment variables from .env
load_dotenv()

db = SQLAlchemy()

login_manager = LoginManager()

def create_app():
    app = Flask(__name__)
    app.config['UPLOAD_FOLDER'] = 'static/uploads/'
    app.config['SECRET_KEY'] = os.getenv("SECRET_KEY", "fallback_secret_key")
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    
    
    migrate = Migrate(app, db)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'main.login'
    
    def markdown_filter(text):
        return markdown.markdown(text)

    # Register the filter with Jinja
    app.jinja_env.filters['markdown'] = markdown_filter

    # Create database tables (This should be handled by migrations)
    # with app.app_context():
    #     db.create_all()

    # Import and register the main blueprint
    from app.routes import main
    app.register_blueprint(main)

    return app

@login_manager.user_loader
def load_user(user_id):
    from app.models import User
    return User.query.get(int(user_id))
