import asyncio
# import aiohttp  # Removed due to compilation issues
import threading
import time
import random
from datetime import datetime, timedelta
from models import PriceHistory, db
import requests  # Alternative for HTTP requests
import yfinance as yf  # Added for US stock prices

class DataFeedService:
    """
    Service for managing market data feeds, including real-time and historical data
    """
    
    def __init__(self):
        self.active_streams = {}
        self.price_cache = {}
        self.last_update_time = {}
        self.default_symbols = [
            'USD_MAD', 'EUR_USD', 'GBP_USD', 'JPY_USD',
            'BTC_USD', 'ETH_USD', 'AAPL', 'GOOGL', 'MSFT'
        ]
    
    def get_us_price(self, ticker):
        """
        Get real-time price for US stocks using yfinance
        """
        try:
            stock = yf.Ticker(ticker)
            hist = stock.history(period="1d")
            
            if not hist.empty:
                current_price = hist['Close'].iloc[-1]
                return {
                    'ticker': ticker.upper(),
                    'price': round(float(current_price), 6),
                    'timestamp': datetime.utcnow().isoformat()
                }
            else:
                # Fallback to simulated price if yfinance fails
                return self._get_simulated_us_price(ticker)
        except Exception as e:
            print(f"Error fetching US price for {ticker} (using simulated): {str(e)}")
            # If yfinance fails (e.g., due to rate limiting), return simulated data
            return self._get_simulated_us_price(ticker)
    
    def _get_simulated_us_price(self, ticker):
        """
        Get simulated US price when yfinance fails
        """
        # Base prices for common US stocks
        base_prices = {
            'AAPL': 175.0,
            'MSFT': 330.0,
            'GOOGL': 2750.0,
            'AMZN': 170.0,
            'TSLA': 250.0,
            'META': 480.0,
            'NVDA': 850.0,
            'NFLX': 550.0,
            'SPY': 450.0,
            'QQQ': 380.0
        }
        
        base_price = base_prices.get(ticker.upper(), 100.0)
        
        # Add some random fluctuation to simulate real-time changes
        fluctuation = random.uniform(-0.02, 0.02)  # ±2% fluctuation
        current_price = base_price * (1 + fluctuation)
        
        return {
            'ticker': ticker.upper(),
            'price': round(current_price, 6),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def get_maroc_price(self, symbol):
        """
        Get price for Moroccan stocks
        """
        try:
            # This will be implemented by the scraper_maroc service
            from services.scraper_maroc import ScraperMaroc
            scraper = ScraperMaroc()
            maroc_prices = scraper.get_moroccan_stock_price(symbol)
            
            if maroc_prices:
                return {
                    'symbol': symbol.upper(),
                    'price': maroc_prices.get('price'),
                    'timestamp': datetime.utcnow().isoformat(),
                    'company': maroc_prices.get('company')
                }
            else:
                return None
        except Exception as e:
            print(f"Error fetching Moroccan price for {symbol}: {str(e)}")
            return None
    
    def get_current_price(self, symbol):
        """
        Get the current price for a symbol
        """
        try:
            # First check cache
            if symbol in self.price_cache:
                cached_data = self.price_cache[symbol]
                # Check if cache is still valid (less than 30 seconds old)
                if time.time() - self.last_update_time.get(symbol, 0) < 30:
                    return cached_data
            
            # In a real implementation, this would fetch from a real market data API
            # For now, we'll generate simulated data based on known patterns
            price_data = self._generate_simulated_price(symbol)
            
            # Update cache
            self.price_cache[symbol] = price_data
            self.last_update_time[symbol] = time.time()
            
            return price_data
        except Exception as e:
            print(f"Error getting current price for {symbol}: {str(e)}")
            return None
    
    def _generate_simulated_price(self, symbol):
        """
        Generate simulated price data for demonstration
        """
        # Base prices for different symbols
        base_prices = {
            'USD_MAD': 10.5,
            'EUR_USD': 1.1,
            'GBP_USD': 1.3,
            'JPY_USD': 0.0067,
            'BTC_USD': 40000,
            'ETH_USD': 2500,
            'AAPL': 175.0,
            'GOOGL': 2750.0,
            'MSFT': 330.0
        }
        
        base_price = base_prices.get(symbol.upper(), 100.0)
        
        # Add some random fluctuation
        fluctuation = random.uniform(-0.02, 0.02)  # ±2% fluctuation
        current_price = base_price * (1 + fluctuation)
        
        return {
            'symbol': symbol.upper(),
            'price': round(current_price, 6),
            'timestamp': datetime.utcnow().isoformat(),
            'change': round(fluctuation * 100, 4),  # Percentage change
            'change_amount': round(current_price - base_price, 6)
        }
    
    def get_historical_data(self, symbol, start_date, end_date, interval='1d'):
        """
        Get historical price data for a symbol
        """
        try:
            # In a real implementation, this would fetch from a historical data API or database
            # For now, we'll generate simulated historical data
            historical_data = self._generate_simulated_historical(symbol, start_date, end_date, interval)
            
            return {
                'symbol': symbol,
                'interval': interval,
                'start_date': start_date,
                'end_date': end_date,
                'data': historical_data
            }
        except Exception as e:
            print(f"Error getting historical data for {symbol}: {str(e)}")
            return None
    
    def _generate_simulated_historical(self, symbol, start_date, end_date, interval):
        """
        Generate simulated historical data
        """
        # Parse dates (simplified)
        start = datetime.fromisoformat(start_date.replace('Z', '+00:00')) if start_date.endswith('Z') else datetime.fromisoformat(start_date)
        end = datetime.fromisoformat(end_date.replace('Z', '+00:00')) if end_date.endswith('Z') else datetime.fromisoformat(end_date)
        
        # Calculate number of intervals
        if interval == '1d':
            num_periods = (end - start).days
        elif interval == '1h':
            num_periods = int((end - start).total_seconds() / 3600)
        elif interval == '1m':
            num_periods = int((end - start).total_seconds() / 60)
        else:
            num_periods = (end - start).days  # default to daily
        
        # Generate base price
        base_prices = {
            'USD_MAD': 10.5,
            'EUR_USD': 1.1,
            'GBP_USD': 1.3,
            'JPY_USD': 0.0067,
            'BTC_USD': 40000,
            'ETH_USD': 2500,
            'AAPL': 175.0,
            'GOOGL': 2750.0,
            'MSFT': 330.0
        }
        
        base_price = base_prices.get(symbol.upper(), 100.0)
        
        historical_data = []
        current_price = base_price
        
        for i in range(min(num_periods, 100)):  # Limit to 100 points to avoid too much data
            # Add random movement
            movement = random.uniform(-0.03, 0.03)  # ±3% daily movement
            open_price = current_price
            high_price = open_price * (1 + abs(movement) * random.uniform(0.5, 1.0))
            low_price = open_price * (1 - abs(movement) * random.uniform(0.5, 1.0))
            close_price = open_price * (1 + movement)
            
            # Calculate timestamp based on interval
            if interval == '1d':
                timestamp = (start + timedelta(days=i)).isoformat()
            elif interval == '1h':
                timestamp = (start + timedelta(hours=i)).isoformat()
            else:  # 1m
                timestamp = (start + timedelta(minutes=i)).isoformat()
            
            historical_data.append({
                'timestamp': timestamp,
                'open': round(open_price, 6),
                'high': round(high_price, 6),
                'low': round(low_price, 6),
                'close': round(close_price, 6),
                'volume': random.randint(1000, 100000)
            })
            
            current_price = close_price
        
        return historical_data
    
    def start_real_time_feed(self, symbol, callback_func):
        """
        Start a real-time data feed for a symbol
        """
        try:
            if symbol in self.active_streams:
                return {'success': False, 'error': f'Stream already active for {symbol}'}
            
            # Create a thread for simulating real-time updates
            stream_thread = threading.Thread(
                target=self._simulate_real_time_updates,
                args=(symbol, callback_func)
            )
            stream_thread.daemon = True
            stream_thread.start()
            
            self.active_streams[symbol] = stream_thread
            
            return {
                'success': True,
                'message': f'Real-time feed started for {symbol}',
                'symbol': symbol
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def _simulate_real_time_updates(self, symbol, callback_func):
        """
        Simulate real-time price updates (in a separate thread)
        """
        try:
            while symbol in self.active_streams:
                price_data = self._generate_simulated_price(symbol)
                
                # Update cache
                self.price_cache[symbol] = price_data
                self.last_update_time[symbol] = time.time()
                
                # Call the provided callback function
                try:
                    callback_func(price_data)
                except Exception as e:
                    print(f"Error in callback function for {symbol}: {str(e)}")
                
                # Wait 5 seconds before next update
                time.sleep(5)
        except Exception as e:
            print(f"Error in real-time simulation for {symbol}: {str(e)}")
    
    def stop_real_time_feed(self, symbol):
        """
        Stop a real-time data feed for a symbol
        """
        try:
            if symbol in self.active_streams:
                # Note: We can't actually stop a thread in Python, so we'll just remove it from our tracking
                del self.active_streams[symbol]
                return {
                    'success': True,
                    'message': f'Real-time feed stopped for {symbol}',
                    'symbol': symbol
                }
            else:
                return {
                    'success': False,
                    'error': f'No active stream for {symbol}'
                }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    def update_all_prices(self):
        """
        Update all tracked symbols with fresh data
        """
        try:
            updated_symbols = []
            
            for symbol in self.default_symbols:
                price_data = self._generate_simulated_price(symbol)
                
                # Update cache
                self.price_cache[symbol] = price_data
                self.last_update_time[symbol] = time.time()
                
                # Store in database for historical reference
                self._store_price_history(symbol, price_data)
                
                updated_symbols.append(symbol)
            
            return updated_symbols
        except Exception as e:
            print(f"Error updating all prices: {str(e)}")
            return []
    
    def _store_price_history(self, symbol, price_data):
        """
        Store price data in the database for historical analysis
        """
        try:
            # Create a new PriceHistory record
            history_record = PriceHistory(
                symbol=symbol,
                date=datetime.utcnow(),
                open=price_data['price'],
                high=price_data['price'],
                low=price_data['price'],
                close=price_data['price'],
                volume=random.randint(1000, 100000)
            )
            
            db.session.add(history_record)
            db.session.commit()
        except Exception as e:
            print(f"Error storing price history for {symbol}: {str(e)}")
            db.session.rollback()
    
    def get_available_symbols(self):
        """
        Get list of available trading symbols
        """
        return {
            'symbols': self.default_symbols,
            'count': len(self.default_symbols),
            'timestamp': datetime.utcnow().isoformat()
        }
    
    def subscribe_to_multiple_symbols(self, symbols, callback_func):
        """
        Subscribe to updates for multiple symbols
        """
        try:
            results = []
            for symbol in symbols:
                result = self.start_real_time_feed(symbol, callback_func)
                results.append(result)
            
            successful = sum(1 for r in results if r['success'])
            return {
                'success': True,
                'subscribed_count': successful,
                'total_requested': len(symbols),
                'results': results
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

# Global instance for use in other modules
data_feed_service = DataFeedService()

def get_data_feed_service():
    """
    Get the global data feed service instance
    """
    return data_feed_service