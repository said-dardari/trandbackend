from flask import Blueprint, jsonify
from models import db, User, Trade, Challenge, Equity
from sqlalchemy import func, desc, and_
from datetime import datetime, timedelta

leaderboard_bp = Blueprint('leaderboard', __name__)

@leaderboard_bp.route('/api/leaderboard', methods=['GET'])
def get_leaderboard():
    try:
        now = datetime.utcnow()
        start_of_month = datetime(now.year, now.month, 1)
        if now.month == 12:
            start_of_next_month = datetime(now.year + 1, 1, 1)
        else:
            start_of_next_month = datetime(now.year, now.month + 1, 1)
        
        # Compute leaderboard using latest equity profit percentage per user within the month
        leaderboard_query = db.session.query(
            User.id.label('user_id'),
            User.username,
            func.max(Equity.profit_loss_percentage).label('profit_percentage')
        ).join(Challenge, Challenge.user_id == User.id)\
         .join(Equity, Equity.challenge_id == Challenge.id)\
         .filter(and_(Equity.timestamp >= start_of_month, Equity.timestamp < start_of_next_month))\
         .group_by(User.id, User.username)\
         .order_by(desc('profit_percentage'))\
         .limit(10)
        
        results = leaderboard_query.all()
        
        leaderboard = []
        for i, row in enumerate(results, 1):
            leaderboard.append({
                'rank': i,
                'user_id': row.user_id,
                'username': row.username,
                'total_profit': 0.0,
                'profit_percentage': float(row.profit_percentage) if row.profit_percentage is not None else 0.0
            })
        
        return jsonify({
            'status': 'success',
            'leaderboard': leaderboard,
            'total_users': len(leaderboard)
        }), 200
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to fetch leaderboard: {str(e)}'
        }), 500

@leaderboard_bp.route('/api/leaderboard/challenge/<int:challenge_id>', methods=['GET'])
def get_challenge_leaderboard(challenge_id):
    """
    Get leaderboard for a specific challenge
    """
    try:
        # Check if challenge exists
        challenge = Challenge.query.get(challenge_id)
        if not challenge:
            return jsonify({
                'status': 'error',
                'message': 'Challenge not found'
            }), 404
        
        # Query to get participants of this challenge ordered by profit
        challenge_leaderboard = db.session.query(
            User.id,
            User.username,
            Equity.profit_loss,
            Equity.profit_loss_percentage,
            Equity.timestamp
        ).join(Challenge, Challenge.user_id == User.id)\
         .join(Equity, Equity.challenge_id == Challenge.id)\
         .filter(Challenge.id == challenge_id)\
         .order_by(desc(Equity.profit_loss_percentage))\
         .limit(10)\
         .all()
        
        # Format results
        leaderboard = []
        for i, (user_id, username, profit_loss, profit_percentage, timestamp) in enumerate(challenge_leaderboard, 1):
            leaderboard.append({
                'rank': i,
                'user_id': user_id,
                'username': username,
                'profit': float(profit_loss) if profit_loss else 0.0,
                'profit_percentage': float(profit_percentage) if profit_percentage else 0.0,
                'last_updated': timestamp.isoformat() if timestamp else None
            })
        
        return jsonify({
            'status': 'success',
            'challenge_id': challenge_id,
            'challenge_name': challenge.name,
            'leaderboard': leaderboard
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to fetch challenge leaderboard: {str(e)}'
        }), 500

@leaderboard_bp.route('/api/user/<int:user_id>/stats', methods=['GET'])
def get_user_stats(user_id):
    """
    Get detailed statistics for a specific user
    """
    try:
        # Check if user exists
        user = User.query.get(user_id)
        if not user:
            return jsonify({
                'status': 'error',
                'message': 'User not found'
            }), 404
        
        # Get user's challenges and their performance
        user_challenges = db.session.query(
            Challenge.id,
            Challenge.name,
            Challenge.initial_balance,
            Challenge.current_balance,
            Challenge.status,
            func.max(Equity.profit_loss).label('max_profit'),
            func.max(Equity.profit_loss_percentage).label('max_profit_percentage'),
            func.count(Trade.id).label('total_trades')
        ).outerjoin(Equity, Equity.challenge_id == Challenge.id)\
         .outerjoin(Trade, Trade.challenge_id == Challenge.id)\
         .filter(Challenge.user_id == user_id)\
         .group_by(Challenge.id, Challenge.name, Challenge.initial_balance, 
                  Challenge.current_balance, Challenge.status)\
         .all()
        
        # Calculate overall stats
        total_challenges = len(user_challenges)
        completed_challenges = sum(1 for c in user_challenges if c.status == 'completed')
        total_profit = sum(float(c.max_profit) if c.max_profit else 0.0 for c in user_challenges)
        avg_profit_percentage = sum(float(c.max_profit_percentage) if c.max_profit_percentage else 0.0 
                                  for c in user_challenges) / total_challenges if total_challenges > 0 else 0.0
        total_trades = sum(c.total_trades for c in user_challenges)
        
        # Format challenge details
        challenges = []
        for challenge in user_challenges:
            challenges.append({
                'challenge_id': challenge.id,
                'name': challenge.name,
                'initial_balance': float(challenge.initial_balance),
                'current_balance': float(challenge.current_balance),
                'status': challenge.status,
                'max_profit': float(challenge.max_profit) if challenge.max_profit else 0.0,
                'max_profit_percentage': float(challenge.max_profit_percentage) if challenge.max_profit_percentage else 0.0,
                'total_trades': challenge.total_trades
            })
        
        return jsonify({
            'status': 'success',
            'user_id': user_id,
            'username': user.username,
            'overall_stats': {
                'total_challenges': total_challenges,
                'completed_challenges': completed_challenges,
                'total_profit': total_profit,
                'average_profit_percentage': round(avg_profit_percentage, 2),
                'total_trades': total_trades
            },
            'challenges': challenges
        }), 200
        
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': f'Failed to fetch user stats: {str(e)}'
        }), 500
