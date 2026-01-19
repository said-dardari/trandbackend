import os

# JWT Secret Key - in production, always use environment variable
SECRET_KEY = os.environ.get('JWT_SECRET', 'fallback_secret_key_for_development')

# Database configuration
DATABASE_URL = os.environ.get('DATABASE_URL', 'sqlite:///trading.db')

# PayPal configuration (TEST MODE)
PAYPAL_CONFIG = {
    'client_id': os.environ.get('PAYPAL_CLIENT_ID', 'test_client_id_12345'),
    'secret': os.environ.get('PAYPAL_SECRET', 'test_secret_67890'),
    'mode': 'sandbox'  # sandbox for testing, live for production
}

# SuperAdmin PayPal credentials storage
SUPERADMIN_PAYPAL_CREDENTIALS = {
    'client_id': '',
    'secret': '',
    'webhook_id': ''
}

# Plan configurations with specific pricing
PLANS = {
    'starter': {'duration_days': 30, 'price': 200, 'features': ['basic_trading', 'limited_access']},
    'pro': {'duration_days': 90, 'price': 500, 'features': ['advanced_trading', 'full_access', 'analytics']},
    'elite': {'duration_days': 365, 'price': 1000, 'features': ['premium_features', 'priority_support', 'exclusive_content']}
}

# Payment methods
PAYMENT_METHODS = ['cmi', 'crypto', 'paypal']