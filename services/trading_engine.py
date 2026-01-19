from models import Portfolio, Position, Transaction, Trade, Equity, Challenge, db
import datetime
from decimal import Decimal
from sqlalchemy import func, and_
from datetime import date

class TradingEngine:
    """
    Core trading engine that handles trading operations, position management,
    and portfolio tracking.
    """
    
    def __init__(self):
        self.fee_rate = 0.001  # 0.1% fee per trade
    
    def apply_trade(self, challenge_id, user_id, symbol, trade_type, quantity, price):
        """
        Apply a trade to a challenge and update positions
        
        Args:
            challenge_id: ID of the challenge
            user_id: ID of the user
            symbol: Trading symbol (e.g., AAPL)
            trade_type: 'buy' or 'sell'
            quantity: Number of units to trade
            price: Price at which to execute the trade
        
        Returns:
            Dictionary with trade execution details
        """
        try:
            print(f"apply_trade called with: challenge_id={challenge_id}, user_id={user_id}, symbol={symbol}, trade_type={trade_type}, quantity={quantity}, price={price}")
            
            # Get the challenge
            challenge = Challenge.query.get(challenge_id)
            if not challenge:
                return {
                    'success': False,
                    'error': 'Challenge not found'
                }
            
            # Calculate costs
            total_amount = Decimal(str(quantity)) * Decimal(str(price))
            fees = total_amount * Decimal(str(self.fee_rate))
            
            if trade_type.lower() == 'buy':
                net_amount = total_amount + fees
                
                # Convert challenge balance to Decimal for comparison
                challenge_balance_decimal = Decimal(str(challenge.current_balance))
                
                # Check if user has enough balance for buy orders
                if challenge_balance_decimal < net_amount:
                    return {
                        'success': False,
                        'error': f'Insufficient balance for this buy. Cost: {float(net_amount):.2f} > Balance: {float(challenge.current_balance):.2f}',
                        'balance': float(challenge.current_balance),
                        'needed': float(net_amount)
                    }
                
                # Deduct from balance (convert back to float for storage)
                challenge.current_balance = float(challenge_balance_decimal - net_amount)
            elif trade_type.lower() == 'sell':
                # For sell trades, we need to check if the user has the position
                # First, calculate the user's current position in this symbol
                trades = Trade.query.filter_by(challenge_id=challenge_id, symbol=symbol).all()
                total_bought = Decimal('0')
                total_sold = Decimal('0')
                
                for trade in trades:
                    trade_quantity = Decimal(str(trade.quantity))
                    if trade.trade_type == 'buy':
                        total_bought += trade_quantity
                    elif trade.trade_type == 'sell':
                        total_sold += trade_quantity
                
                current_position = total_bought - total_sold
                
                # Check if user has enough quantity to sell
                requested_quantity = Decimal(str(quantity))
                if current_position < requested_quantity:
                    return {
                        'success': False,
                        'error': f'Insufficient position to sell. Available: {float(current_position)}, Requested: {float(requested_quantity)}',
                        'available': float(current_position),
                        'requested': float(requested_quantity)
                    }
                
                # Add to balance
                net_amount = total_amount - fees
                challenge_balance_decimal = Decimal(str(challenge.current_balance))
                challenge.current_balance = float(challenge_balance_decimal + net_amount)
            else:
                return {
                    'success': False,
                    'error': 'Invalid trade type. Use "buy" or "sell"'
                }
            
            # Create trade record
            trade = Trade(
                challenge_id=challenge_id,
                user_id=user_id,
                symbol=symbol,
                trade_type=trade_type.lower(),
                quantity=quantity,
                price=price,
                pnl=0.0  # Actual P&L will be calculated based on equity
            )
            db.session.add(trade)
            
            # Update challenge
            db.session.commit()
            
            return {
                'success': True,
                'trade_id': trade.id,
                'challenge_id': challenge_id,
                'trade_type': trade_type,
                'symbol': symbol,
                'quantity': quantity,
                'price': price,
                'fees': float(fees),
                'net_amount': float(net_amount),
                'new_balance': float(challenge.current_balance)
            }
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': str(e)
            }
    
    def calculate_equity(self, challenge_id):
        """
        Calculate the current equity for a challenge
        
        Args:
            challenge_id: ID of the challenge
        
        Returns:
            Dictionary with equity calculation results
        """
        try:
            challenge = Challenge.query.get(challenge_id)
            if not challenge:
                return {
                    'success': False,
                    'error': 'Challenge not found'
                }
            
            # Get all trades for this challenge
            trades = Trade.query.filter_by(challenge_id=challenge_id).order_by(Trade.timestamp).all()
            
            # Calculate equity based on current cash balance from the challenge record + value of open positions
            current_cash_balance = Decimal(str(challenge.current_balance))
                        
            # Calculate positions from trades
            positions = {}
            for trade in trades:
                symbol = trade.symbol
                if symbol not in positions:
                    positions[symbol] = {'quantity': 0, 'avg_price': 0}
                            
                if trade.trade_type == 'buy':
                    # Calculate new average price and quantity for position
                    prev_qty = positions[symbol]['quantity']
                    prev_cost = positions[symbol]['avg_price'] * prev_qty
                    new_cost = float(trade.price) * float(trade.quantity)
                    new_qty = prev_qty + float(trade.quantity)
                                
                    if new_qty > 0:
                        new_avg_price = (prev_cost + new_cost) / new_qty if new_qty > 0 else 0
                        positions[symbol]['avg_price'] = new_avg_price
                        positions[symbol]['quantity'] = new_qty
                elif trade.trade_type == 'sell':
                    # Sell reduces position quantity
                    sell_qty = float(trade.quantity)
                    current_qty = positions[symbol]['quantity']
                                
                    if current_qty >= sell_qty:
                        # Partial or complete sell
                        remaining_qty = current_qty - sell_qty
                        positions[symbol]['quantity'] = remaining_qty
                                    
                        # Update avg price only if there are remaining shares
                        if remaining_qty > 0:
                            positions[symbol]['avg_price'] = positions[symbol]['avg_price']
                        else:
                            # Position closed
                            positions[symbol]['avg_price'] = 0
                                
            # Calculate value of open positions using current market prices
            open_positions_value = 0
            for symbol, position_data in positions.items():
                if position_data['quantity'] > 0:
                    # Get current market price for the symbol
                    current_price = self.get_current_price(symbol)
                    if not current_price:
                        current_price = position_data['avg_price']
                    position_value = position_data['quantity'] * current_price
                    open_positions_value += position_value
                        
            # Calculate equity: current cash balance + value of open positions
            equity = current_cash_balance + Decimal(str(open_positions_value))
            
            # Calculate profit/loss percentage
            initial_balance = Decimal(str(challenge.initial_balance))
            profit_loss = equity - initial_balance
            profit_loss_percentage = (profit_loss / initial_balance) * Decimal('100') if initial_balance != 0 else Decimal('0')
            
            # Create equity record
            equity_record = Equity(
                challenge_id=challenge_id,
                balance=float(current_cash_balance),
                equity=float(equity),
                profit_loss=float(profit_loss),
                profit_loss_percentage=float(profit_loss_percentage)
            )
            db.session.add(equity_record)
            db.session.commit()
            
            return {
                'success': True,
                'challenge_id': challenge_id,
                'balance': float(current_cash_balance),
                'equity': float(equity),
                'profit_loss': float(profit_loss),
                'profit_loss_percentage': float(profit_loss_percentage),
                'timestamp': datetime.datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def calculate_daily_drawdown(self, challenge_id, current_equity):
        """
        Calculate the daily drawdown percentage for a challenge
        
        Args:
            challenge_id: ID of the challenge
            current_equity: Current equity value
        
        Returns:
            Daily drawdown percentage
        """
        try:
            # Get the equity at the start of the current day
            start_of_day_equity = self.get_start_of_day_equity(challenge_id)
            
            if start_of_day_equity > 0:
                daily_change = ((current_equity - start_of_day_equity) / start_of_day_equity) * 100
                # Daily drawdown is negative daily change (losses)
                return daily_change if daily_change < 0 else 0
            else:
                # If no previous equity exists, use the initial balance
                challenge = Challenge.query.get(challenge_id)
                if challenge and challenge.initial_balance > 0:
                    daily_change = ((current_equity - challenge.initial_balance) / challenge.initial_balance) * 100
                    return daily_change if daily_change < 0 else 0
                else:
                    return 0
        except Exception as e:
            print(f"Error calculating daily drawdown: {str(e)}")
            return 0
    
    def get_daily_equity(self, challenge_id, date):
        """
        Get equity for a specific date
        
        Args:
            challenge_id: ID of the challenge
            date: Date to get equity for (datetime.date object)
        
        Returns:
            Equity record for the given date or None if not found
        """
        # Find equity records for the challenge on the given date
        start_of_day = datetime.datetime.combine(date, datetime.time.min)
        end_of_day = datetime.datetime.combine(date, datetime.time.max)
        
        equity_record = Equity.query.filter(
            and_(
                Equity.challenge_id == challenge_id,
                Equity.timestamp >= start_of_day,
                Equity.timestamp <= end_of_day
            )
        ).order_by(Equity.timestamp.desc()).first()
        
        return equity_record
    
    def get_start_of_day_equity(self, challenge_id):
        """
        Get the equity at the start of the current trading day
        
        Args:
            challenge_id: ID of the challenge
        
        Returns:
            Equity value at the start of the day
        """
        today = date.today()
        start_of_today = datetime.datetime.combine(today, datetime.time.min)
        
        # Find the most recent equity before the start of today
        prev_equity = Equity.query.filter(
            and_(
                Equity.challenge_id == challenge_id,
                Equity.timestamp < start_of_today
            )
        ).order_by(Equity.timestamp.desc()).first()
        
        if prev_equity:
            return prev_equity.equity
        else:
            # If no previous equity exists, use the initial balance
            challenge = Challenge.query.get(challenge_id)
            return float(challenge.initial_balance) if challenge else 0.0
    
    def evaluate_rules(self, challenge_id):
        """
        Evaluate challenge rules and determine status
        
        Rules:
        - Initial balance = 5000
        - Daily max loss = -5%
        - Total max loss = -10%
        - Profit target = +10%
        
        Args:
            challenge_id: ID of the challenge
        
        Returns:
            Dictionary with rule evaluation results
        """
        try:
            # Calculate current equity
            equity_result = self.calculate_equity(challenge_id)
            if not equity_result['success']:
                return equity_result
            
            challenge = Challenge.query.get(challenge_id)
            if not challenge:
                return {
                    'success': False,
                    'error': 'Challenge not found'
                }
            
            current_profit_loss_percentage = equity_result['profit_loss_percentage']
            
            # Get the equity at the start of the current day
            start_of_day_equity = self.get_start_of_day_equity(challenge_id)
            
            # Calculate daily change if we have previous equity
            daily_change_percentage = 0
            if start_of_day_equity > 0:
                current_equity = equity_result['equity']
                daily_change = ((current_equity - start_of_day_equity) / start_of_day_equity) * 100
                daily_change_percentage = daily_change
            
            # Check rules
            if daily_change_percentage <= -5:  # Daily max loss exceeded
                challenge.status = 'failed'
                db.session.commit()
                return {
                    'success': True,
                    'status': 'failed',
                    'reason': f'Daily max loss of -5% exceeded. Daily change: {daily_change_percentage:.2f}%',
                    'profit_loss_percentage': current_profit_loss_percentage,
                    'daily_change_percentage': daily_change_percentage
                }
            elif current_profit_loss_percentage <= -10:  # Total max loss reached
                challenge.status = 'failed'
                db.session.commit()
                return {
                    'success': True,
                    'status': 'failed',
                    'reason': 'Total max loss of -10% reached',
                    'profit_loss_percentage': current_profit_loss_percentage,
                    'daily_change_percentage': daily_change_percentage
                }
            elif current_profit_loss_percentage >= 10:  # Profit target reached
                challenge.status = 'completed'
                db.session.commit()
                return {
                    'success': True,
                    'status': 'completed',
                    'reason': 'Profit target of +10% reached',
                    'profit_loss_percentage': current_profit_loss_percentage,
                    'daily_change_percentage': daily_change_percentage
                }
            else:  # Still active
                challenge.status = 'active'
                db.session.commit()
                return {
                    'success': True,
                    'status': 'active',
                    'profit_loss_percentage': current_profit_loss_percentage,
                    'daily_change_percentage': daily_change_percentage,
                    'rules_status': {
                        'daily_max_loss': 'not_exceeded',
                        'total_max_loss': 'not_exceeded',
                        'profit_target': 'not_reached',
                        'current_daily_change': daily_change_percentage
                    }
                }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def run_background_rule_evaluation(self):
        """
        Background task that evaluates rules for all active challenges
        This method can be called periodically to check rule compliance
        """
        try:
            # Get all active challenges
            active_challenges = Challenge.query.filter_by(status='active').all()
            
            results = []
            for challenge in active_challenges:
                result = self.evaluate_rules(challenge.id)
                if result['success']:
                    results.append({
                        'challenge_id': challenge.id,
                        'status': result.get('status', 'active'),
                        'reason': result.get('reason', ''),
                        'profit_loss_percentage': result.get('profit_loss_percentage', 0)
                    })
            
            return {
                'success': True,
                'evaluated_challenges': len(results),
                'results': results
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e)
            }
    
    def place_order(self, user_id, symbol, order_type, quantity, price, challenge_id=None):
        """
        Place a new order (buy/sell)
        
        Args:
            user_id: ID of the user placing the order
            symbol: Trading symbol (e.g., USD_MAD)
            order_type: 'buy' or 'sell'
            quantity: Number of units to buy/sell
            price: Price at which to execute the trade
            challenge_id: Optional challenge ID for challenge-specific trading
        
        Returns:
            Dictionary with order execution details
        """
        try:
            if challenge_id:
                # Execute trade in the context of a challenge
                return self.apply_trade(challenge_id, user_id, symbol, order_type, quantity, price)
            else:
                # Execute regular trade (non-challenge)
                # Get user's portfolio
                portfolio = Portfolio.query.filter_by(user_id=user_id).first()
                if not portfolio:
                    # Create a new portfolio if it doesn't exist
                    portfolio = Portfolio(
                        user_id=user_id,
                        balance=Decimal('10000.00'),  # Starting balance
                        total_value=Decimal('10000.00')
                    )
                    db.session.add(portfolio)
                
                # Calculate total cost/earnings
                total_amount = Decimal(str(quantity)) * Decimal(str(price))
                fees = total_amount * Decimal(str(self.fee_rate))
                net_amount = total_amount + fees if order_type.lower() == 'buy' else total_amount - fees
                
                # Check if user has enough balance for buy orders
                if order_type.lower() == 'buy':
                    if portfolio.balance < net_amount:
                        return {
                            'success': False,
                            'error': 'Insufficient balance for this trade',
                            'balance': float(portfolio.balance),
                            'needed': float(net_amount)
                        }
                    
                    # Deduct from balance
                    portfolio.balance -= net_amount
                elif order_type.lower() == 'sell':
                    # Check if user has the position to sell
                    position = Position.query.filter_by(
                        user_id=user_id,
                        symbol=symbol
                    ).first()
                    
                    if not position or position.quantity < quantity:
                        return {
                            'success': False,
                            'error': 'Insufficient position to sell',
                            'available_quantity': position.quantity if position else 0,
                            'requested_quantity': quantity
                        }
                    
                    # Add to balance
                    portfolio.balance += net_amount
                else:
                    return {
                        'success': False,
                        'error': 'Invalid order type. Use "buy" or "sell"'
                    }
                
                # Update or create position
                position = Position.query.filter_by(
                    user_id=user_id,
                    symbol=symbol
                ).first()
                
                if not position:
                    # Create new position
                    position = Position(
                        user_id=user_id,
                        symbol=symbol,
                        quantity=quantity if order_type.lower() == 'buy' else -quantity,
                        avg_price=price
                    )
                    db.session.add(position)
                else:
                    # Update existing position
                    if order_type.lower() == 'buy':
                        # Buying more of the same symbol
                        new_quantity = position.quantity + quantity
                        new_total_value = (position.avg_price * position.quantity) + (price * quantity)
                        new_avg_price = new_total_value / new_quantity
                        position.avg_price = float(new_avg_price)
                        position.quantity = new_quantity
                    else:
                        # Selling
                        new_quantity = position.quantity - quantity
                        if new_quantity == 0:
                            # Remove position if fully sold
                            db.session.delete(position)
                        else:
                            position.quantity = new_quantity
                
                # Create transaction record
                transaction = Transaction(
                    user_id=user_id,
                    symbol=symbol,
                    transaction_type=order_type.lower(),
                    quantity=quantity,
                    price=price,
                    fees=float(fees),
                    total_amount=float(net_amount)
                )
                db.session.add(transaction)
                
                # Update portfolio total value
                portfolio.total_value = self.calculate_portfolio_value(user_id)
                
                # Commit all changes
                db.session.commit()
                
                return {
                    'success': True,
                    'transaction_id': transaction.id,
                    'order_type': order_type,
                    'symbol': symbol,
                    'quantity': quantity,
                    'price': price,
                    'fees': float(fees),
                    'net_amount': float(net_amount),
                    'portfolio_balance': float(portfolio.balance),
                    'portfolio_total_value': float(portfolio.total_value)
                }
        except Exception as e:
            db.session.rollback()
            return {
                'success': False,
                'error': str(e)
            }
    
    def calculate_portfolio_value(self, user_id, challenge_id=None):
        """
        Calculate the total value of a user's portfolio
        """
        try:
            # Get all positions for the user
            query = Position.query.filter_by(user_id=user_id)
            if challenge_id:
                query = query.filter_by(challenge_id=challenge_id)
            else:
                query = query.filter_by(challenge_id=None)
                
            positions = query.all()
            
            # Get current prices for each symbol
            total_value = 0
            for position in positions:
                # In a real implementation, this would fetch current market prices
                # For now, we'll use a placeholder function
                current_price = self.get_current_price(position.symbol)
                if current_price:
                    position_value = position.quantity * current_price
                    total_value += position_value
            
            # Add cash balance
            query = Portfolio.query.filter_by(user_id=user_id)
            if challenge_id:
                query = query.filter_by(challenge_id=challenge_id)
            else:
                query = query.filter_by(challenge_id=None)
                
            portfolio = query.first()
            
            if portfolio:
                total_value += float(portfolio.balance)
            
            return total_value
        except Exception as e:
            print(f"Error calculating portfolio value: {str(e)}")
            return 0
    
    def get_current_price(self, symbol):
        """
        Get current market price for a symbol
        In a real implementation, this would connect to a market data provider
        """
        # Placeholder implementation - in reality this would fetch from an API
        # This is just for demonstration purposes
        prices = {
            'USD_MAD': 10.5,
            'EUR_USD': 1.1,
            'GBP_USD': 1.3,
            'JPY_USD': 0.0067,
            'BTC_USD': 40000,
            'ETH_USD': 2500,
            'AAPL': 175.0,
            'GOOGL': 2750,
            'MSFT': 330
        }
        return prices.get(symbol.upper(), 0)
    
    def get_portfolio_summary(self, user_id, challenge_id=None):
        """
        Get a summary of the user's portfolio
        """
        try:
            query = Portfolio.query.filter_by(user_id=user_id)
            if challenge_id:
                query = query.filter_by(challenge_id=challenge_id)
            else:
                query = query.filter_by(challenge_id=None)
                
            portfolio = query.first()
            
            if not portfolio:
                return {
                    'balance': 0,
                    'total_value': 0,
                    'positions': [],
                    'transactions': []
                }
            
            # Get positions
            pos_query = Position.query.filter_by(user_id=user_id)
            if challenge_id:
                pos_query = pos_query.filter_by(challenge_id=challenge_id)
            else:
                pos_query = pos_query.filter_by(challenge_id=None)
                
            positions = pos_query.all()
            
            # Get recent transactions
            trans_query = Transaction.query.filter_by(user_id=user_id)
            if challenge_id:
                trans_query = trans_query.filter_by(challenge_id=challenge_id)
            else:
                trans_query = trans_query.filter_by(challenge_id=None)
                
            transactions = trans_query.order_by(Transaction.timestamp.desc()).limit(10).all()
            
            return {
                'balance': float(portfolio.balance),
                'total_value': float(portfolio.total_value),
                'positions': [{
                    'symbol': pos.symbol,
                    'quantity': pos.quantity,
                    'avg_price': pos.avg_price,
                    'current_price': self.get_current_price(pos.symbol),
                    'value': pos.quantity * self.get_current_price(pos.symbol)
                } for pos in positions],
                'recent_transactions': [{
                    'symbol': trans.symbol,
                    'type': trans.transaction_type,
                    'quantity': trans.quantity,
                    'price': trans.price,
                    'fees': trans.fees,
                    'timestamp': trans.timestamp.isoformat()
                } for trans in transactions]
            }
        except Exception as e:
            return {
                'error': str(e),
                'balance': 0,
                'total_value': 0,
                'positions': [],
                'transactions': []
            }
    
    def close_position(self, user_id, symbol, challenge_id=None):
        """
        Close a position by selling all holdings of a symbol
        """
        pos_query = Position.query.filter_by(
            user_id=user_id,
            symbol=symbol
        )
        if challenge_id:
            pos_query = pos_query.filter_by(challenge_id=challenge_id)
        else:
            pos_query = pos_query.filter_by(challenge_id=None)
            
        position = pos_query.first()
    
        if not position:
            return {
                'success': False,
                'error': f'No position found for symbol {symbol}'
            }
    
        # Sell all holdings at current market price
        current_price = self.get_current_price(symbol)
        if not current_price:
            return {
                'success': False,
                'error': f'Could not get current price for {symbol}'
            }
    
        return self.place_order(
            user_id=user_id,
            symbol=symbol,
            order_type='sell',
            quantity=position.quantity,
            price=current_price,
            challenge_id=challenge_id
        )
