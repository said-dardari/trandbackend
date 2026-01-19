from flask import Blueprint, request, jsonify
from models import Payment, User, Challenge, UserChallenge, db
import uuid
import datetime
import time
import jwt
from config import SECRET_KEY, PLANS, PAYMENT_METHODS, SUPERADMIN_PAYPAL_CREDENTIALS

payment_bp = Blueprint('payment', __name__)

def get_authenticated_user_id():
    """Helper function to get user ID from JWT token in request header"""
    auth_header = request.headers.get('Authorization')
    if not auth_header:
        return None
    
    try:
        token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
        payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
        return payload['userId']
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

@payment_bp.route('/api/payment/checkout', methods=['POST'])
def checkout():
    """Mock payment simulation with 3-second loading"""
    try:
        # Verify user is authenticated
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        
        # Validate required fields
        if not data:
            return jsonify({'error': 'Request body is required'}), 400
            
        plan = data.get('plan')
        method = data.get('method')
        
        # Validate inputs
        if not plan:
            return jsonify({'error': 'Plan is required'}), 400
        if plan not in ['starter', 'pro', 'elite']:
            return jsonify({'error': f'Invalid plan. Valid options: starter, pro, elite'}), 400
            
        if not method:
            return jsonify({'error': 'Payment method is required'}), 400
        if method not in ['cmi', 'crypto', 'paypal']:
            return jsonify({'error': f'Invalid payment method. Valid options: cmi, crypto, paypal'}), 400
            
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Simulate 3-second payment processing
        time.sleep(3)
        
        # Create a new challenge for this purchase
        new_challenge = Challenge(
            name=f"{plan.title()} Plan Challenge {datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}",
            description=f"{plan.title()} plan challenge with premium features",
            initial_balance=5000.00,
            current_balance=5000.00,
            status='active',
            user_id=user_id,
            end_date=datetime.datetime.utcnow() + datetime.timedelta(days=PLANS[plan]['duration_days'])
        )
        
        db.session.add(new_challenge)
        db.session.flush()  # Get the challenge ID without committing
        
        # Create user_challenge record
        user_challenge = UserChallenge(
            user_id=user_id,
            challenge_id=new_challenge.id,
            plan_type=plan,
            payment_method=method,
            status='active',
            expires_at=datetime.datetime.utcnow() + datetime.timedelta(days=PLANS[plan]['duration_days'])
        )
        
        db.session.add(user_challenge)
        db.session.commit()
        
        return jsonify({
            'status': 'success',
            'message': f'{plan.title()} plan purchased successfully for {PLANS[plan]["price"]} DH',
            'challenge_id': new_challenge.id,
            'user_challenge_id': user_challenge.id,
            'plan': plan,
            'payment_method': method,
            'price': PLANS[plan]['price'],
            'duration_days': PLANS[plan]['duration_days'],
            'features': PLANS[plan]['features'],
            'expires_at': user_challenge.expires_at.isoformat()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Payment processing failed: {str(e)}'}), 500

@payment_bp.route('/payments', methods=['GET'])
def get_payments():
    """Get all payments for the authenticated user"""
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
            
        payments = Payment.query.filter_by(user_id=user_id).all()
        
        return jsonify([{
            'id': p.id,
            'user_id': p.user_id,
            'amount': p.amount,
            'currency': p.currency,
            'payment_method': p.payment_method,
            'status': p.status,
            'transaction_id': p.transaction_id,
            'created_at': p.created_at.isoformat(),
            'completed_at': p.completed_at.isoformat() if p.completed_at else None
        } for p in payments]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/payments', methods=['POST'])
def create_payment():
    """Create a new payment"""
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        data = request.get_json()
        
        required_fields = ['amount', 'currency', 'payment_method']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        user_exists = User.query.get(user_id) is not None
        if not user_exists:
            return jsonify({'error': 'User not found'}), 404
        
        transaction_id = str(uuid.uuid4())
        
        new_payment = Payment(
            user_id=user_id,
            amount=data['amount'],
            currency=data['currency'].upper(),
            payment_method=data['payment_method'],
            status='pending',
            transaction_id=transaction_id
        )
        
        db.session.add(new_payment)
        db.session.commit()
        
        return jsonify({
            'id': new_payment.id,
            'user_id': new_payment.user_id,
            'amount': new_payment.amount,
            'currency': new_payment.currency,
            'payment_method': new_payment.payment_method,
            'status': new_payment.status,
            'transaction_id': new_payment.transaction_id,
            'created_at': new_payment.created_at.isoformat()
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/payments/<int:payment_id>', methods=['GET'])
def get_payment(payment_id):
    """Get details for a specific payment"""
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        payment = Payment.query.filter_by(id=payment_id, user_id=user_id).first()
        if not payment:
            return jsonify({'error': 'Payment not found'}), 404
        
        return jsonify({
            'id': payment.id,
            'user_id': payment.user_id,
            'amount': payment.amount,
            'currency': payment.currency,
            'payment_method': payment.payment_method,
            'status': payment.status,
            'transaction_id': payment.transaction_id,
            'created_at': payment.created_at.isoformat(),
            'completed_at': payment.completed_at.isoformat() if payment.completed_at else None
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/payments/<int:payment_id>/process', methods=['POST'])
def process_payment(payment_id):
    """Process a payment (simulate payment processing)"""
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        payment = Payment.query.filter_by(id=payment_id, user_id=user_id).first()
        if not payment:
            return jsonify({'error': 'Payment not found'}), 404
        
        if payment.status != 'pending':
            return jsonify({'error': 'Payment is not in pending status'}), 400
        
        # Simulate payment processing - 90% success rate
        import random
        success = random.random() > 0.1
        
        if success:
            payment.status = 'completed'
            payment.completed_at = datetime.datetime.utcnow()
        else:
            payment.status = 'failed'
        
        db.session.commit()
        
        return jsonify({
            'id': payment.id,
            'status': payment.status,
            'message': 'Payment processed successfully' if success else 'Payment failed'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/payments/<int:payment_id>/cancel', methods=['POST'])
def cancel_payment(payment_id):
    """Cancel a pending payment"""
    try:
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        payment = Payment.query.filter_by(id=payment_id, user_id=user_id).first()
        if not payment:
            return jsonify({'error': 'Payment not found'}), 404
        
        if payment.status != 'pending':
            return jsonify({'error': 'Cannot cancel payment that is not pending'}), 400
        
        payment.status = 'cancelled'
        payment.completed_at = datetime.datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'id': payment.id,
            'status': payment.status,
            'message': 'Payment cancelled successfully'
        }), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/api/payments/methods', methods=['GET'])
def get_payment_methods():
    """Get available payment methods"""
    try:
        # Verify user is authenticated
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        payment_methods = [
            {'id': 'cmi', 'name': 'CMI Payment', 'currency': 'DH'},
            {'id': 'crypto', 'name': 'Cryptocurrency', 'currency': 'Crypto'},
            {'id': 'paypal', 'name': 'PayPal', 'currency': 'USD/EUR'}
        ]
        
        return jsonify({'methods': payment_methods}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/api/plans', methods=['GET'])
def get_plans():
    """Get available subscription plans"""
    try:
        # Verify user is authenticated
        user_id = get_authenticated_user_id()
        if not user_id:
            return jsonify({'error': 'Authentication required'}), 401
        
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        plans_list = []
        for plan_key, plan_details in PLANS.items():
            plans_list.append({
                'name': plan_key,
                'display_name': plan_key.title(),
                'price': plan_details['price'],
                'currency': 'DH',
                'duration_days': plan_details['duration_days'],
                'features': plan_details['features']
            })
        
        return jsonify({'plans': plans_list}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# PayPal Configuration Endpoints for SuperAdmin
@payment_bp.route('/api/admin/paypal/configure', methods=['POST'])
def configure_paypal():
    """SuperAdmin endpoint to configure PayPal credentials"""
    try:
        data = request.get_json()
        
        # In a real implementation, you'd authenticate superadmin here
        # For this demo, we'll simulate the update
        required_fields = ['client_id', 'secret', 'webhook_id']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Update the PayPal credentials (in a real app, store in secure database)
        SUPERADMIN_PAYPAL_CREDENTIALS.update({
            'client_id': data['client_id'],
            'secret': data['secret'],
            'webhook_id': data['webhook_id']
        })
        
        return jsonify({
            'message': 'PayPal credentials configured successfully',
            'configured': True
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to configure PayPal: {str(e)}'}), 500

@payment_bp.route('/api/admin/paypal/status', methods=['GET'])
def get_paypal_status():
    """SuperAdmin endpoint to check PayPal configuration status"""
    try:
        # Check if PayPal is properly configured
        configured = bool(SUPERADMIN_PAYPAL_CREDENTIALS.get('client_id') and 
                         SUPERADMIN_PAYPAL_CREDENTIALS.get('secret'))
        
        return jsonify({
            'configured': configured,
            'has_client_id': bool(SUPERADMIN_PAYPAL_CREDENTIALS.get('client_id')),
            'has_secret': bool(SUPERADMIN_PAYPAL_CREDENTIALS.get('secret')),
            'has_webhook': bool(SUPERADMIN_PAYPAL_CREDENTIALS.get('webhook_id'))
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to get PayPal status: {str(e)}'}), 500

# Initialize PayPal (TEST MODE)
def initialize_paypal():
    """Initialize PayPal SDK with test credentials"""
    try:
        # In a real implementation, you would initialize the PayPal SDK here
        # For this mock implementation, we'll just log the configuration
        from config import PAYPAL_CONFIG
        print("PayPal initialized in TEST MODE")
        print(f"Client ID: {PAYPAL_CONFIG['client_id']}")
        print(f"Secret: {PAYPAL_CONFIG['secret']}")
        print(f"Mode: {PAYPAL_CONFIG['mode']}")
        return True
    except Exception as e:
        print(f"Failed to initialize PayPal: {str(e)}")
        return False

# Initialize PayPal when module loads
initialize_paypal()