from flask import Blueprint, request, jsonify
from services.data_feed import DataFeedService
from datetime import datetime
import random

ai_bp = Blueprint('ai', __name__)

def _compute_signal(change_pct):
    if change_pct is None:
        return {'signal': 'hold', 'confidence': 0.5}
    if change_pct > 1.0:
        return {'signal': 'buy', 'confidence': min(0.9, 0.6 + change_pct / 100)}
    elif change_pct < -1.0:
        return {'signal': 'sell', 'confidence': min(0.9, 0.6 + abs(change_pct) / 100)}
    else:
        return {'signal': 'hold', 'confidence': 0.6}

@ai_bp.route('/api/ai/signals/<symbol>', methods=['GET'])
def get_signals(symbol):
    try:
        feed = DataFeedService()
        price_data = feed.get_current_price(symbol.upper())
        change_pct = price_data.get('change', 0) if price_data else 0
        signal = _compute_signal(change_pct)
        stop_level = None
        if price_data:
            # Simple stop based on change magnitude
            stop_level = round(price_data['price'] * (0.98 if signal['signal'] == 'buy' else 1.02), 6)
        return jsonify({
            'symbol': symbol.upper(),
            'price': price_data['price'] if price_data else None,
            'timestamp': datetime.utcnow().isoformat(),
            'change_pct': change_pct,
            'signal': signal['signal'],
            'confidence': signal['confidence'],
            'stop_level': stop_level
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/api/ai/trade_plan/<symbol>', methods=['GET'])
def get_trade_plan(symbol):
    try:
        market = request.args.get('market', 'us').lower()
        feed = DataFeedService()
        price_data = feed.get_current_price(symbol.upper())
        price = price_data['price'] if price_data else None
        # Simple heuristic entries/exits based on current price
        if price:
            entry = round(price * 0.995, 6)
            take_profit = round(price * 1.01, 6)
            stop_loss = round(price * 0.985, 6)
        else:
            entry = take_profit = stop_loss = None
        risk_level = 'medium'
        if price_data and abs(price_data.get('change', 0)) > 1.5:
            risk_level = 'high'
        elif price_data and abs(price_data.get('change', 0)) < 0.5:
            risk_level = 'low'
        return jsonify({
            'symbol': symbol.upper(),
            'market': market,
            'price': price,
            'risk_level': risk_level,
            'recommended': {
                'entry': entry,
                'take_profit': take_profit,
                'stop_loss': stop_loss
            }
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/api/ai/risk/<symbol>', methods=['GET'])
def get_risk(symbol):
    try:
        feed = DataFeedService()
        # Simulate volatility using random or change percentage
        price_data = feed.get_current_price(symbol.upper())
        base_vol = abs(price_data.get('change', 0)) if price_data else random.uniform(0.2, 2.5)
        volatility = round(base_vol + random.uniform(0, 0.5), 3)
        alerts = []
        if volatility > 2.0:
            alerts.append('High volatility detected')
        if price_data and price_data.get('change', 0) < -1.5:
            alerts.append('Potential drawdown risk')
        auto_filter = 'avoid' if volatility > 2.0 else 'caution' if volatility > 1.0 else 'ok'
        return jsonify({
            'symbol': symbol.upper(),
            'volatility_index': volatility,
            'alerts': alerts,
            'auto_filter': auto_filter,
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@ai_bp.route('/api/ai/filter', methods=['GET'])
def get_filtered_opportunities():
    try:
        feed = DataFeedService()
        symbols = feed.get_available_symbols()['symbols']
        good = []
        high_risk = []
        for s in symbols:
            pd = feed.get_current_price(s)
            change = pd.get('change', 0) if pd else 0
            vol = abs(change) + random.uniform(0, 0.5)
            score = (change / 2.0) - vol  # simple score
            item = {
                'symbol': s,
                'price': pd['price'] if pd else None,
                'change_pct': change,
                'volatility_index': round(vol, 3),
                'score': round(score, 3)
            }
            if vol > 2.0 or score < -0.5:
                high_risk.append(item)
            else:
                good.append(item)
        # Sort good by score descending
        good.sort(key=lambda x: x['score'], reverse=True)
        return jsonify({
            'good_trades': good[:10],
            'high_risk_trades': high_risk[:10],
            'timestamp': datetime.utcnow().isoformat()
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
