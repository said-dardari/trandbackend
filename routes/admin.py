from flask import Blueprint, request, jsonify
from models import Admin, User, Challenge, Trade, db
from werkzeug.security import check_password_hash, generate_password_hash
import jwt
from datetime import datetime, timedelta
from config import SECRET_KEY
from functools import wraps

admin_bp = Blueprint('admin', __name__)

def admin_required(f):
    """Decorator to require admin authentication"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            admin_id = payload['adminId']
            
            # Verify admin exists and is active
            admin = Admin.query.get(admin_id)
            if not admin or not admin.is_active:
                return jsonify({'error': 'Admin account not found or inactive'}), 401
                
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        except Exception:
            return jsonify({'error': 'Invalid token format'}), 401
            
        # Add admin to request context
        request.admin = admin
        return f(*args, **kwargs)
    return decorated_function

def superadmin_required(f):
    """Decorator to require superadmin role"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        # First check if admin is authenticated
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            admin_id = payload['adminId']
            
            admin = Admin.query.get(admin_id)
            if not admin or not admin.is_active:
                return jsonify({'error': 'Admin account not found or inactive'}), 401
                
            # Check if superadmin
            if admin.role != 'superadmin':
                return jsonify({'error': 'SuperAdmin access required'}), 403
                
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        except Exception:
            return jsonify({'error': 'Invalid token format'}), 401
            
        # Add admin to request context
        request.admin = admin
        return f(*args, **kwargs)
    return decorated_function

@admin_bp.route('/api/admin/login', methods=['POST'])
def admin_login():
    """Admin login endpoint"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not all(key in data for key in ['email', 'password']):
            return jsonify({'error': 'Email and password are required'}), 400
        
        # Find admin
        admin = Admin.query.filter_by(email=data['email']).first()
        
        if not admin:
            return jsonify({'error': 'Invalid credentials'}), 401
        
        if not admin.is_active:
            return jsonify({'error': 'Account is deactivated'}), 401
        
        # Verify password
        if not check_password_hash(admin.password_hash, data['password']):
            return jsonify({'error': 'Invalid credentials'}), 401
        
        # Update last login
        admin.last_login = datetime.utcnow()
        db.session.commit()
        
        # Generate JWT token
        token = jwt.encode({
            'adminId': admin.id,
            'role': admin.role,
            'exp': datetime.utcnow() + timedelta(days=7)
        }, SECRET_KEY, algorithm='HS256')
        
        return jsonify({
            'success': True,
            'token': token,
            'admin': {
                'id': admin.id,
                'username': admin.username,
                'email': admin.email,
                'role': admin.role,
                'last_login': admin.last_login.isoformat() if admin.last_login else None
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Server error during login: {str(e)}'}), 500

@admin_bp.route('/api/admin/profile', methods=['GET'])
@admin_required
def get_admin_profile():
    """Get admin profile (protected route)"""
    try:
        admin = request.admin
        return jsonify({
            'admin': {
                'id': admin.id,
                'username': admin.username,
                'email': admin.email,
                'role': admin.role,
                'is_active': admin.is_active,
                'created_at': admin.created_at.isoformat() if admin.created_at else None,
                'last_login': admin.last_login.isoformat() if admin.last_login else None
            }
        }), 200
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@admin_bp.route('/api/admin/users', methods=['GET'])
@admin_required
def get_all_users():
    """Get all users with their challenges"""
    try:
        # Get pagination parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        # Query users with pagination
        users_query = User.query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        users_data = []
        for user in users_query.items:
            # Get user's challenges
            challenges = Challenge.query.filter_by(user_id=user.id).all()
            challenges_data = []
            
            for challenge in challenges:
                # Get challenge trades count
                trades_count = Trade.query.filter_by(challenge_id=challenge.id).count()
                
                challenges_data.append({
                    'id': challenge.id,
                    'name': challenge.name,
                    'status': challenge.status,
                    'initial_balance': float(challenge.initial_balance),
                    'current_balance': float(challenge.current_balance),
                    'start_date': challenge.start_date.isoformat(),
                    'end_date': challenge.end_date.isoformat(),
                    'trades_count': trades_count,
                    'created_at': challenge.created_at.isoformat()
                })
            
            users_data.append({
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'challenges': challenges_data,
                'challenges_count': len(challenges)
            })
        
        return jsonify({
            'users': users_data,
            'pagination': {
                'page': users_query.page,
                'pages': users_query.pages,
                'per_page': users_query.per_page,
                'total': users_query.total
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@admin_bp.route('/api/admin/users/<int:user_id>', methods=['GET'])
@admin_required
def get_user_detail(user_id):
    """Get detailed information for a specific user"""
    try:
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get user's challenges with detailed information
        challenges = Challenge.query.filter_by(user_id=user_id).all()
        challenges_data = []
        
        for challenge in challenges:
            # Get all trades for this challenge
            trades = Trade.query.filter_by(challenge_id=challenge.id).order_by(Trade.timestamp.desc()).all()
            
            # Calculate statistics
            total_trades = len(trades)
            buy_trades = len([t for t in trades if t.trade_type == 'buy'])
            sell_trades = len([t for t in trades if t.trade_type == 'sell'])
            
            # Get latest equity record
            from models import Equity
            latest_equity = Equity.query.filter_by(challenge_id=challenge.id).order_by(Equity.timestamp.desc()).first()
            
            trades_data = [{
                'id': trade.id,
                'symbol': trade.symbol,
                'trade_type': trade.trade_type,
                'quantity': float(trade.quantity),
                'price': float(trade.price),
                'timestamp': trade.timestamp.isoformat()
            } for trade in trades[:50]]  # Limit to last 50 trades
            
            challenges_data.append({
                'id': challenge.id,
                'name': challenge.name,
                'description': challenge.description,
                'status': challenge.status,
                'initial_balance': float(challenge.initial_balance),
                'current_balance': float(challenge.current_balance),
                'start_date': challenge.start_date.isoformat(),
                'end_date': challenge.end_date.isoformat(),
                'created_at': challenge.created_at.isoformat(),
                'trades': trades_data,
                'trades_count': total_trades,
                'buy_trades': buy_trades,
                'sell_trades': sell_trades,
                'latest_equity': {
                    'equity': float(latest_equity.equity) if latest_equity else float(challenge.current_balance),
                    'profit_loss': float(latest_equity.profit_loss) if latest_equity else 0.0,
                    'profit_loss_percentage': float(latest_equity.profit_loss_percentage) if latest_equity else 0.0,
                    'timestamp': latest_equity.timestamp.isoformat() if latest_equity else None
                } if latest_equity else None
            })
        
        return jsonify({
            'user': {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'is_active': user.is_active,
                'created_at': user.created_at.isoformat() if user.created_at else None,
                'updated_at': user.updated_at.isoformat() if user.updated_at else None
            },
            'challenges': challenges_data
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@admin_bp.route('/api/admin/challenges/<int:challenge_id>/status', methods=['PUT'])
@admin_required
def update_challenge_status(challenge_id):
    """Manually update challenge status (ADMIN and SUPERADMIN)"""
    try:
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return jsonify({'error': 'Challenge not found'}), 404
        
        data = request.get_json()
        if not data or 'status' not in data:
            return jsonify({'error': 'Status is required'}), 400
        
        new_status = data['status'].lower()
        valid_statuses = ['active', 'failed', 'completed']
        
        if new_status not in valid_statuses:
            return jsonify({'error': f'Invalid status. Must be one of: {valid_statuses}'}), 400
        
        old_status = challenge.status
        challenge.status = new_status
        challenge.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Challenge status updated from {old_status} to {new_status}',
            'challenge': {
                'id': challenge.id,
                'name': challenge.name,
                'status': challenge.status
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@admin_bp.route('/api/admin/challenges/<int:challenge_id>/balance', methods=['PUT'])
@superadmin_required
def adjust_challenge_balance(challenge_id):
    """Adjust challenge balance (SUPERADMIN only)"""
    try:
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return jsonify({'error': 'Challenge not found'}), 404
        
        data = request.get_json()
        if not data or 'new_balance' not in data:
            return jsonify({'error': 'New balance is required'}), 400
        
        try:
            new_balance = float(data['new_balance'])
            if new_balance < 0:
                return jsonify({'error': 'Balance cannot be negative'}), 400
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid balance value'}), 400
        
        old_balance = float(challenge.current_balance)
        challenge.current_balance = new_balance
        challenge.updated_at = datetime.utcnow()
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Challenge balance updated from ${old_balance:.2f} to ${new_balance:.2f}',
            'challenge': {
                'id': challenge.id,
                'name': challenge.name,
                'old_balance': old_balance,
                'new_balance': new_balance
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Server error: {str(e)}'}), 500

@admin_bp.route('/api/admin/stats', methods=['GET'])
@admin_required
def get_admin_stats():
    """Get platform statistics for admin dashboard"""
    try:
        # Get counts
        total_users = User.query.count()
        total_challenges = Challenge.query.count()
        active_challenges = Challenge.query.filter_by(status='active').count()
        completed_challenges = Challenge.query.filter_by(status='completed').count()
        failed_challenges = Challenge.query.filter_by(status='failed').count()
        total_trades = Trade.query.count()
        total_admins = Admin.query.count()
        
        # Get recent activity
        recent_users = User.query.order_by(User.created_at.desc()).limit(5).all()
        recent_challenges = Challenge.query.order_by(Challenge.created_at.desc()).limit(5).all()
        
        recent_users_data = [{
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'created_at': user.created_at.isoformat()
        } for user in recent_users]
        
        recent_challenges_data = [{
            'id': challenge.id,
            'name': challenge.name,
            'user_id': challenge.user_id,
            'status': challenge.status,
            'created_at': challenge.created_at.isoformat()
        } for challenge in recent_challenges]
        
        return jsonify({
            'stats': {
                'total_users': total_users,
                'total_challenges': total_challenges,
                'active_challenges': active_challenges,
                'completed_challenges': completed_challenges,
                'failed_challenges': failed_challenges,
                'total_trades': total_trades,
                'total_admins': total_admins
            },
            'recent_activity': {
                'users': recent_users_data,
                'challenges': recent_challenges_data
            }
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Server error: {str(e)}'}), 500