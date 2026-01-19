from flask import Blueprint, jsonify
from datetime import datetime

news_bp = Blueprint('news', __name__)

# Simple simulated news items
_NEWS = [
    {'title': 'Fed Signals Cautious Approach on Rates', 'source': 'Reuters', 'symbol': 'SPY'},
    {'title': 'Bitcoin Surges Above Key Resistance', 'source': 'CoinDesk', 'symbol': 'BTC'},
    {'title': 'Tech Stocks Rally on Earnings Beat', 'source': 'Bloomberg', 'symbol': 'QQQ'},
    {'title': 'Oil Prices Dip Amid Supply Concerns', 'source': 'WSJ', 'symbol': 'USO'}
]

def _summarize(text):
    # Simple heuristic summary: truncate and add key phrase
    if len(text) <= 120:
        return text
    return text[:117] + '...'

@news_bp.route('/api/news/feed', methods=['GET'])
def get_news_feed():
    try:
        items = []
        for n in _NEWS:
            items.append({
                'title': n['title'],
                'source': n['source'],
                'symbol': n['symbol'],
                'summary': _summarize(n['title']),
                'timestamp': datetime.utcnow().isoformat()
            })
        return jsonify({'news': items}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
