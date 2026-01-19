from flask import Blueprint, request, jsonify
# Import TradingEngine locally to avoid circular imports
from models import Challenge, db, User
import datetime
from datetime import timedelta
import jwt
from config import SECRET_KEY

challenge_bp = Blueprint('challenge', __name__)

@challenge_bp.route('/api/challenge/start', methods=['POST'])
def start_challenge():
    """Create a new challenge assigned to user"""
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            user_id = payload['userId']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        
        # Verify user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        
        # Get optional challenge name from request body, otherwise use default
        data = request.get_json()
        challenge_name = data.get('name', f"Challenge_{datetime.datetime.utcnow().strftime('%Y%m%d_%H%M%S')}")
        duration = data.get('duration', 30)  # Default to 30 days
        
        # Create new challenge with default settings
        new_challenge = Challenge(
            name=challenge_name,
            description=data.get('description', 'Trading challenge with risk management rules'),
            initial_balance=5000.00,  # As per requirements
            current_balance=5000.00,
            status='active',
            user_id=user_id,
            end_date=datetime.datetime.utcnow() + timedelta(days=duration)
        )
        
        db.session.add(new_challenge)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'challenge_id': new_challenge.id,
            'name': new_challenge.name,
            'initial_balance': float(new_challenge.initial_balance),
            'current_balance': float(new_challenge.current_balance),
            'status': new_challenge.status,
            'start_date': new_challenge.start_date.isoformat(),
            'end_date': new_challenge.end_date.isoformat(),
            'user_id': new_challenge.user_id
        }), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@challenge_bp.route('/api/challenge/trade', methods=['POST'])
def make_trade():
    """Add trade entry and recalculate equity"""
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            authenticated_user_id = payload['userId']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        
        data = request.get_json()
        
        # Validate required fields
        required_fields = ['challenge_id', 'symbol', 'trade_type', 'quantity', 'price']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400
        
        # Verify challenge exists and is active
        try:
            challenge_id_val = int(data['challenge_id'])
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid challenge_id'}), 400
        
        challenge = Challenge.query.get(challenge_id_val)
        if not challenge:
            return jsonify({'error': 'Challenge not found'}), 404
        
        if challenge.status != 'active':
            return jsonify({'error': f'Challenge is not active. Current status: {challenge.status}'}), 400
        
        # Verify user owns this challenge using the authenticated user_id
        if challenge.user_id != authenticated_user_id:
            return jsonify({'error': 'Unauthorized: User does not own this challenge'}), 403
        
        # Execute the trade using the trading engine
        from services.trading_engine import TradingEngine
        trading_engine = TradingEngine()
        trade_result = trading_engine.apply_trade(
            challenge_id=int(data['challenge_id']),
            user_id=authenticated_user_id,
            symbol=str(data['symbol']),
            trade_type=str(data['trade_type']),
            quantity=float(data['quantity']),
            price=float(data['price'])
        )
        
        if not trade_result['success']:
            return jsonify(trade_result), 400
        
        # Recalculate equity after the trade
        equity_result = trading_engine.calculate_equity(challenge_id_val)
        if not equity_result['success']:
            return jsonify({'error': equity_result['error']}), 500
        
        # Evaluate rules after each trade to check challenge status
        rules_result = trading_engine.evaluate_rules(challenge_id_val)
        if not rules_result['success']:
            return jsonify({'error': rules_result['error']}), 500
        
        # Get the challenge for additional data
        challenge = Challenge.query.get(challenge_id_val)
        if not challenge:
            return jsonify({'error': 'Challenge not found after trade'}), 500
        
        # Prepare response with metrics in the same format as status endpoint
        response = {
            'success': True,
            'trade': trade_result,
            'challenge_id': challenge.id,
            'name': challenge.name,
            'status': challenge.status,
            'initial_balance': float(challenge.initial_balance),
            'current_balance': float(challenge.current_balance),
            'equity': equity_result['equity'],
            'profit_loss': equity_result['profit_loss'],
            'profit_loss_percentage': equity_result['profit_loss_percentage'],
            # Calculate daily drawdown
            'daily_drawdown_percentage': trading_engine.calculate_daily_drawdown(challenge_id_val, equity_result['equity']),
            'total_drawdown_percentage': abs(equity_result['profit_loss_percentage']) if equity_result['profit_loss_percentage'] < 0 else 0,
            'profit_target_progress_percentage': equity_result['profit_loss_percentage'] if equity_result['profit_loss_percentage'] > 0 else 0,
            'updated_at': equity_result['timestamp']
        }
        
        # Include challenge status changes
        if 'status' in rules_result:
            response['status'] = rules_result['status']
            if 'reason' in rules_result:
                response['status_reason'] = rules_result['reason']
        
        return jsonify(response), 200
    except Exception as e:
        import traceback
        error_details = {
            'error': str(e),
            'traceback': traceback.format_exc(),
            'type': type(e).__name__,
            'request_data': request.get_json() if request.is_json else None
        }
        print(f"Trade endpoint error: {error_details}")
        return jsonify(error_details), 500

@challenge_bp.route('/api/challenge/status', methods=['GET'])
def get_challenge_status():
    """Return current equity, profit %, status"""
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            user_id = payload['userId']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        
        # Get challenge_id from query parameters
        challenge_id_str = request.args.get('challenge_id')
        
        if not challenge_id_str:
            return jsonify({'error': 'challenge_id is required'}), 400
        
        try:
            challenge_id = int(challenge_id_str)
        except (ValueError, TypeError):
            return jsonify({'error': 'Invalid challenge_id'}), 400
        
        # Verify challenge exists and belongs to the authenticated user
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return jsonify({'error': 'Challenge not found'}), 404
        
        if challenge.user_id != user_id:
            return jsonify({'error': 'Unauthorized: User does not own this challenge'}), 403
        
        # Calculate current equity
        from services.trading_engine import TradingEngine
        trading_engine = TradingEngine()
        equity_result = trading_engine.calculate_equity(challenge_id)
        if not equity_result['success']:
            return jsonify({'error': equity_result['error']}), 500
        
        # Compute drawdowns and progress values without changing status
        profit_loss_pct = equity_result['profit_loss_percentage']
        start_of_day_equity = trading_engine.get_start_of_day_equity(challenge_id)
        daily_change_pct = 0
        if start_of_day_equity and start_of_day_equity > 0:
            daily_change_pct = ((equity_result['equity'] - start_of_day_equity) / start_of_day_equity) * 100
        total_drawdown_pct = profit_loss_pct if profit_loss_pct < 0 else 0
        profit_target_progress_pct = profit_loss_pct if profit_loss_pct > 0 else 0
        
        return jsonify({
            'challenge_id': challenge.id,
            'name': challenge.name,
            'status': challenge.status,  # Current status from database
            'initial_balance': float(challenge.initial_balance),
            'current_balance': float(challenge.current_balance),
            'equity': equity_result['equity'],
            'profit_loss': equity_result['profit_loss'],
            'profit_loss_percentage': profit_loss_pct,
            'daily_drawdown_percentage': daily_change_pct,
            'total_drawdown_percentage': total_drawdown_pct,
            'profit_target_progress_percentage': profit_target_progress_pct,
            'rules_status': {
                'daily_max_loss': 'computed',
                'total_max_loss': 'computed',
                'profit_target': 'computed',
                'current_daily_change': daily_change_pct
            },
            'updated_at': equity_result['timestamp']
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Additional helper endpoints

@challenge_bp.route('/api/challenge/<int:challenge_id>', methods=['GET'])
def get_challenge(challenge_id):
    """Get challenge details by ID"""
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            user_id = payload['userId']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return jsonify({'error': 'Challenge not found'}), 404
        
        # Verify user owns this challenge
        if challenge.user_id != user_id:
            return jsonify({'error': 'Unauthorized: User does not own this challenge'}), 403
        
        return jsonify({
            'id': challenge.id,
            'name': challenge.name,
            'description': challenge.description,
            'initial_balance': float(challenge.initial_balance),
            'current_balance': float(challenge.current_balance),
            'status': challenge.status,
            'start_date': challenge.start_date.isoformat(),
            'end_date': challenge.end_date.isoformat(),
            'user_id': challenge.user_id,
            'created_at': challenge.created_at.isoformat()
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@challenge_bp.route('/api/challenges/user/<int:user_id>', methods=['GET'])
def get_user_challenges(user_id):
    """Get all challenges for a specific user"""
    try:
        # Get token from Authorization header
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return jsonify({'error': 'No token, authorization denied'}), 401
        
        try:
            token = auth_header.split(' ')[1]  # Remove 'Bearer ' prefix
            payload = jwt.decode(token, SECRET_KEY, algorithms=['HS256'])
            authenticated_user_id = payload['userId']
        except jwt.ExpiredSignatureError:
            return jsonify({'error': 'Token has expired'}), 401
        except jwt.InvalidTokenError:
            return jsonify({'error': 'Token is invalid'}), 401
        
        # Verify that the authenticated user is requesting their own challenges
        if authenticated_user_id != user_id:
            return jsonify({'error': 'Unauthorized: Cannot access other user\'s challenges'}), 403
        
        challenges = Challenge.query.filter_by(user_id=user_id).all()
        
        return jsonify({
            'challenges': [{
                'id': c.id,
                'name': c.name,
                'description': c.description,
                'initial_balance': float(c.initial_balance),
                'current_balance': float(c.current_balance),
                'status': c.status,
                'start_date': c.start_date.isoformat(),
                'end_date': c.end_date.isoformat(),
                'created_at': c.created_at.isoformat()
            } for c in challenges]
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
