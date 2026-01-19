from flask import Flask
from flask_cors import CORS
from database import init_db
import os

def create_app():
    app = Flask(__name__)
    
    # Enable CORS for all routes
    CORS(app)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
    app.config['DATABASE_URL'] = os.environ.get('DATABASE_URL', 'sqlite:///trading.db')
    
    # Initialize database
    init_db(app)
    
    # Import and register blueprints
    from routes.auth import auth_bp
    from routes.challenge import challenge_bp
    from routes.prices import prices_bp
    from routes.payment import payment_bp
    from routes.leaderboard import leaderboard_bp
    from routes.ai import ai_bp
    from routes.news import news_bp
    from routes.social import social_bp
    from routes.learning import learning_bp
    from routes.admin import admin_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(challenge_bp)
    app.register_blueprint(prices_bp)
    app.register_blueprint(payment_bp)
    app.register_blueprint(leaderboard_bp)
    app.register_blueprint(ai_bp)
    app.register_blueprint(news_bp)
    app.register_blueprint(social_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(admin_bp)
    
    # Health check endpoint
    @app.route('/')
    def health_check():
        return {'status': 'ok', 'message': 'Trading platform backend is running'}
    
    return app

if __name__ == '__main__':
    app = create_app()
    
    # Start background services
    try:
        from services.background_service import background_service
        background_service.app = app  # Pass the app instance to the background service
        background_service.start_background_service()
    except ImportError as e:
        print(f"Could not start background services: {e}")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
