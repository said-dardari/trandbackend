from datetime import datetime
from decimal import Decimal
import uuid
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    portfolios = db.relationship('Portfolio', backref='user', lazy=True)
    transactions = db.relationship('Transaction', backref='user', lazy=True)
    payments = db.relationship('Payment', backref='user', lazy=True)
    challenges = db.relationship('Challenge', backref='user', lazy=True)
    trades = db.relationship('Trade', backref='user', lazy=True)
    user_challenge_records = db.relationship('UserChallenge', backref='user', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Challenge(db.Model):
    __tablename__ = 'challenges'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime, nullable=False)
    initial_balance = db.Column(db.Numeric(precision=15, scale=2), nullable=False, default=5000.00)
    current_balance = db.Column(db.Numeric(precision=15, scale=2), nullable=False, default=5000.00)
    status = db.Column(db.String(20), default='active')
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    trades = db.relationship('Trade', backref='challenge', lazy=True)
    equities = db.relationship('Equity', backref='challenge', lazy=True)
    
    def __repr__(self):
        return f'<Challenge {self.name}>'

class UserChallenge(db.Model):
    """Link table between users and challenges for purchased plans"""
    __tablename__ = 'user_challenges'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    plan_type = db.Column(db.String(20), nullable=False)  # starter/pro/elite
    payment_method = db.Column(db.String(20), nullable=False)  # cmi/crypto/paypal
    status = db.Column(db.String(20), default='active')  # active/completed/expired
    purchased_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    
    # Relationships - removed backref to avoid conflicts
    # user = db.relationship('User', backref='user_challenge_records')
    challenge = db.relationship('Challenge')
    
    def __repr__(self):
        return f'<UserChallenge user_id={self.user_id} plan={self.plan_type}>'

class Trade(db.Model):
    __tablename__ = 'trades'
    
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)
    trade_type = db.Column(db.String(4), nullable=False)  # 'buy' or 'sell'
    quantity = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    price = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    pnl = db.Column(db.Numeric(precision=15, scale=6), default=0.000000)
    
    def __repr__(self):
        return f'<Trade {self.trade_type} {self.symbol} {self.quantity}@{self.price}>'

class Equity(db.Model):
    __tablename__ = 'equities'
    
    id = db.Column(db.Integer, primary_key=True)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    balance = db.Column(db.Numeric(precision=15, scale=2), nullable=False)
    equity = db.Column(db.Numeric(precision=15, scale=2), nullable=False)
    profit_loss = db.Column(db.Numeric(precision=15, scale=2), nullable=False)
    profit_loss_percentage = db.Column(db.Numeric(precision=5, scale=2), nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Equity challenge_id={self.challenge_id} equity={self.equity}>'

class ChallengeParticipant(db.Model):
    __tablename__ = 'challenge_participants'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=False)
    joined_at = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='active')
    final_rank = db.Column(db.Integer, nullable=True)
    final_score = db.Column(db.Numeric(precision=15, scale=2), nullable=True)
    
    __table_args__ = (db.UniqueConstraint('user_id', 'challenge_id'),)
    
    def __repr__(self):
        return f'<ChallengeParticipant user_id={self.user_id} challenge_id={self.challenge_id}>'

class Portfolio(db.Model):
    __tablename__ = 'portfolios'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=True)
    balance = db.Column(db.Numeric(precision=15, scale=2), default=0.00)
    total_value = db.Column(db.Numeric(precision=15, scale=2), default=0.00)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    positions = db.relationship('Position', backref='portfolio', lazy=True)
    
    def __repr__(self):
        return f'<Portfolio user_id={self.user_id} balance={self.balance}>'

class Position(db.Model):
    __tablename__ = 'positions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    portfolio_id = db.Column(db.Integer, db.ForeignKey('portfolios.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)
    quantity = db.Column(db.Numeric(precision=15, scale=6), default=0.000000)
    avg_price = db.Column(db.Numeric(precision=15, scale=6), default=0.000000)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __repr__(self):
        return f'<Position user_id={self.user_id} symbol={self.symbol} quantity={self.quantity}>'

class Transaction(db.Model):
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    symbol = db.Column(db.String(20), nullable=False)
    transaction_type = db.Column(db.String(10), nullable=False)
    quantity = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    price = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    fees = db.Column(db.Numeric(precision=15, scale=6), default=0.000000)
    total_amount = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    challenge_id = db.Column(db.Integer, db.ForeignKey('challenges.id'), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Transaction user_id={self.user_id} type={self.transaction_type} symbol={self.symbol}>'

class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Numeric(precision=15, scale=2), nullable=False)
    currency = db.Column(db.String(3), default='USD')
    payment_method = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(20), default='pending')
    transaction_id = db.Column(db.String(100), unique=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    completed_at = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<Payment user_id={self.user_id} amount={self.amount} status={self.status}>'

class PriceHistory(db.Model):
    __tablename__ = 'price_history'
    
    id = db.Column(db.Integer, primary_key=True)
    symbol = db.Column(db.String(20), nullable=False)
    date = db.Column(db.DateTime, nullable=False)
    open = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    high = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    low = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    close = db.Column(db.Numeric(precision=15, scale=6), nullable=False)
    volume = db.Column(db.BigInteger, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    __table_args__ = (
        db.Index('idx_symbol_date', 'symbol', 'date'),
    )
    
    def __repr__(self):
        return f'<PriceHistory symbol={self.symbol} date={self.date}>'

class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    title = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default='info')
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<Notification user_id={self.user_id} type={self.notification_type}>'

class ApiKey(db.Model):
    __tablename__ = 'api_keys'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    key = db.Column(db.String(64), unique=True, nullable=False)
    name = db.Column(db.String(100), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    expires_at = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<ApiKey user_id={self.user_id} name={self.name}>'

class Admin(db.Model):
    """Admin model for administrative access to the platform"""
    __tablename__ = 'admins'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='admin')  # admin or superadmin
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime, nullable=True)
    
    def __repr__(self):
        return f'<Admin {self.username} ({self.role})>'