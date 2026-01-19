from flask import Blueprint, request, jsonify
from services.data_feed import DataFeedService
from services.scraper_maroc import ScraperMaroc
from models import PriceHistory, db
import datetime

prices_bp = Blueprint('prices', __name__)

@prices_bp.route('/api/prices/us/<ticker>', methods=['GET'])
def get_us_price(ticker):
    """Get real-time price for US stocks using yfinance"""
    try:
        data_feed = DataFeedService()
        
        # Handle special case for BTC (Bitcoin)
        if ticker.upper() == 'BTC':
            # Use data feed service to get crypto price
            price_data = data_feed._generate_simulated_price('BTC_USD')
            if price_data:
                # Format the response to match expected structure
                return jsonify({
                    'ticker': 'BTC',
                    'price': price_data['price'],
                    'timestamp': price_data['timestamp'],
                    'change': price_data['change'],
                    'change_percent': price_data['change']
                }), 200
            else:
                return jsonify({'error': 'Bitcoin price data not available'}), 404
        
        # For regular US stocks
        price_data = data_feed.get_us_price(ticker)
        
        if price_data:
            return jsonify(price_data), 200
        else:
            return jsonify({'error': f'Price data not found for ticker: {ticker}'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prices_bp.route('/api/prices/forex/<pair>', methods=['GET'])
def get_forex_rate(pair):
    """Get forex/exchange rate using data feed service (e.g., USD_MAD)"""
    try:
        data_feed = DataFeedService()
        price_data = data_feed.get_current_price(pair.upper())
        if price_data:
            return jsonify({
                'symbol': price_data['symbol'],
                'price': price_data['price'],
                'timestamp': price_data['timestamp'],
                'change': price_data.get('change', 0)
            }), 200
        else:
            return jsonify({'error': f'Rate not found for pair: {pair}'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500
@prices_bp.route('/api/prices/maroc/<symbol>', methods=['GET'])
def get_maroc_price(symbol):
    """Get price for Moroccan stocks using scraper_maroc service"""
    try:
        data_feed = DataFeedService()
        price_data = data_feed.get_maroc_price(symbol)
        
        if price_data:
            return jsonify(price_data), 200
        else:
            return jsonify({'error': f'Price data not found for Moroccan symbol: {symbol}'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Keeping the original prices routes for backward compatibility
@prices_bp.route('/prices/<symbol>', methods=['GET'])
def get_price(symbol):
    """Get current price for a symbol"""
    try:
        # In a real implementation, this would fetch from the data feed service
        data_feed = DataFeedService()
        price_data = data_feed.get_current_price(symbol.upper())
        
        if price_data:
            return jsonify(price_data), 200
        else:
            return jsonify({'error': f'Price data not found for symbol: {symbol}'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prices_bp.route('/prices/<symbol>/history', methods=['GET'])
def get_price_history(symbol):
    """Get historical prices for a symbol"""
    try:
        # Query parameters for filtering
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        limit = request.args.get('limit', default=100, type=int)
        
        # In a real implementation, this would fetch from DB or external API
        query = PriceHistory.query.filter(PriceHistory.symbol == symbol.upper())
        
        if start_date:
            query = query.filter(PriceHistory.date >= start_date)
        if end_date:
            query = query.filter(PriceHistory.date <= end_date)
            
        history = query.order_by(PriceHistory.date.desc()).limit(limit).all()
        
        return jsonify([{
            'symbol': h.symbol,
            'date': h.date.isoformat(),
            'open': h.open,
            'high': h.high,
            'low': h.low,
            'close': h.close,
            'volume': h.volume
        } for h in history]), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prices_bp.route('/prices', methods=['GET'])
def get_all_prices():
    """Get current prices for multiple symbols"""
    try:
        symbols = request.args.getlist('symbols')
        if not symbols:
            # Return all available symbols if none specified
            # In practice, this might come from a predefined list
            symbols = ['USD_MAD', 'EUR_USD', 'GBP_USD', 'JPY_USD']
        
        data_feed = DataFeedService()
        prices = {}
        for symbol in symbols:
            price_data = data_feed.get_current_price(symbol.upper())
            if price_data:
                prices[symbol] = price_data
        
        return jsonify({'prices': prices}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prices_bp.route('/prices/<symbol>/live', methods=['GET'])
def get_live_prices(symbol):
    """Get live prices for a symbol (simulated)"""
    try:
        # This would connect to a WebSocket or streaming service in a real implementation
        # For now, we'll return the most recent price from our DB
        latest_price = PriceHistory.query.filter_by(
            symbol=symbol.upper()
        ).order_by(PriceHistory.date.desc()).first()
        
        if latest_price:
            # Simulate live updates by adding small random fluctuations
            import random
            fluctuation = random.uniform(-0.01, 0.01)  # ±1% fluctuation
            live_price = latest_price.close * (1 + fluctuation)
            
            return jsonify({
                'symbol': latest_price.symbol,
                'price': round(live_price, 6),
                'timestamp': datetime.datetime.utcnow().isoformat(),
                'open': latest_price.open,
                'high': latest_price.high,
                'low': latest_price.low,
                'close': latest_price.close,
                'volume': latest_price.volume
            }), 200
        else:
            return jsonify({'error': f'No historical data for symbol: {symbol}'}), 404
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@prices_bp.route('/prices/update', methods=['POST'])
def update_prices():
    """Manually trigger price updates (admin only)"""
    try:
        # This would typically be an admin-only endpoint
        data_feed = DataFeedService()
        updated_symbols = data_feed.update_all_prices()
        
        return jsonify({
            'message': 'Prices updated successfully',
            'updated_symbols': updated_symbols
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500
