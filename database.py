from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from models import db
import os

def init_db(app):
    """
    Initialize database with the Flask app
    """
    # Configure database URI
    database_url = app.config.get('DATABASE_URL', 'sqlite:///trading.db')
    
    # Apply database configuration
    app.config['SQLALCHEMY_DATABASE_URI'] = database_url
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize migration support
    migrate = Migrate(app, db)
    
    # Create tables
    with app.app_context():
        # Create tables without dropping existing data (for development)
        db.create_all()
        
        # Optionally populate with initial data
        create_initial_data()
    
    return db

def create_initial_data():
    """
    Create initial data if needed
    """
    from models import User, Challenge, Admin
    from datetime import datetime, timedelta
    from werkzeug.security import generate_password_hash
    
    # Create a default admin user if none exists
    if not User.query.first():
        admin_user = User(
            username='admin',
            email='admin@trading-platform.com',
            password_hash=generate_password_hash('admin123'),
            is_active=True
        )
        db.session.add(admin_user)
        db.session.commit()
        print("Created default admin user")

    # Create a sample challenge if none exists
    if not Challenge.query.first():
        # Get the first user (admin) to assign the challenge to
        first_user = User.query.first()
        if first_user:
            sample_challenge = Challenge(
                name='Monthly Trading Challenge',
                description='A monthly challenge to test your trading skills',
                start_date=datetime.utcnow(),
                end_date=datetime.utcnow() + timedelta(days=30),
                initial_balance=5000.00,  # Updated to match challenge requirements
                current_balance=5000.00,  # New field
                status='active',
                user_id=first_user.id  # Assign to the actual first user
            )
            db.session.add(sample_challenge)
            db.session.commit()
            print("Created sample challenge")
    
    # Create default admin accounts if none exist
    if not Admin.query.first():
        # Create regular admin
        admin_user = Admin(
            username='admin',
            email='admin@tradesense.ai',
            password_hash=generate_password_hash('admin123'),
            role='admin',
            is_active=True
        )
        db.session.add(admin_user)
        
        # Create superadmin
        superadmin_user = Admin(
            username='superadmin',
            email='superadmin@tradesense.ai',
            password_hash=generate_password_hash('superadmin123'),
            role='superadmin',
            is_active=True
        )
        db.session.add(superadmin_user)
        
        db.session.commit()
        print("Created default admin accounts:")
        print("- Admin: admin@tradesense.ai / admin123")
        print("- SuperAdmin: superadmin@tradesense.ai / superadmin123")

def get_db():
    """
    Get database instance
    """
    return db