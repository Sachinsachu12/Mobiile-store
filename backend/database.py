import os
from flask_sqlalchemy import SQLAlchemy
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

db = SQLAlchemy()

def init_db(app):
    # Set default SQLite database path if not provided in environment
    db_uri = os.getenv('DATABASE_URI')
    if not db_uri:
        # Save SQLite db in the backend directory
        backend_dir = os.path.dirname(os.path.abspath(__file__))
        db_path = os.path.join(backend_dir, 'raja_mobile_store.db')
        db_uri = f'sqlite:///{db_path}'
        
    app.config['SQLALCHEMY_DATABASE_URI'] = db_uri
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    db.init_app(app)
    
    with app.app_context():
        # Create database tables if they do not exist
        db.create_all()
