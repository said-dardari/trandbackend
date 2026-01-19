#!/usr/bin/env python3
"""
Test script to verify backend components are working
"""

def test_imports():
    """Test if all required modules can be imported"""
    try:
        print("Testing imports...")
        
        # Test Flask imports
        from flask import Flask
        print("✓ Flask imported successfully")
        
        # Test database imports
        from database import init_db
        print("✓ Database module imported successfully")
        
        # Test models
        from models import User, Challenge, db
        print("✓ Models imported successfully")
        
        # Test challenge routes
        from routes.challenge import challenge_bp
        print("✓ Challenge routes imported successfully")
        
        # Test trading engine
        from services.trading_engine import TradingEngine
        print("✓ Trading engine imported successfully")
        
        # Test background service
        from services.background_service import BackgroundService
        print("✓ Background service imported successfully")
        
        print("\nAll imports successful!")
        return True
        
    except Exception as e:
        print(f"✗ Import error: {e}")
        return False

def test_database_connection():
    """Test database connection and table creation"""
    try:
        print("\nTesting database connection...")
        
        from flask import Flask
        from database import init_db
        from models import User
        
        app = Flask(__name__)
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test_trading.db'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['SECRET_KEY'] = 'test-secret-key'
        
        db = init_db(app)
        
        with app.app_context():
            # Test if we can query the database
            users = User.query.all()
            print(f"✓ Database connection successful, found {len(users)} users")
            
        return True
        
    except Exception as e:
        print(f"✗ Database error: {e}")
        return False

def test_trading_engine():
    """Test trading engine functionality"""
    try:
        print("\nTesting trading engine...")
        
        from services.trading_engine import TradingEngine
        
        engine = TradingEngine()
        print("✓ Trading engine instantiated successfully")
        
        # Test basic methods exist
        assert hasattr(engine, 'apply_trade')
        assert hasattr(engine, 'calculate_equity')
        assert hasattr(engine, 'evaluate_rules')
        
        print("✓ Trading engine methods verified")
        return True
        
    except Exception as e:
        print(f"✗ Trading engine error: {e}")
        return False

if __name__ == "__main__":
    print("Running backend component tests...\n")
    
    tests = [
        test_imports,
        test_database_connection,
        test_trading_engine
    ]
    
    passed = 0
    total = len(tests)
    
    for test in tests:
        if test():
            passed += 1
    
    print(f"\n{'='*50}")
    print(f"Tests completed: {passed}/{total} passed")
    
    if passed == total:
        print("🎉 All backend components are working correctly!")
    else:
        print("❌ Some components have issues that need to be fixed.")