from app import db, bcrypt, login_manager
from flask_login import UserMixin
from datetime import datetime, timedelta

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128), nullable=False)
    role = db.Column(db.String(20), default='player')  # player / club_owner
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    clubs = db.relationship('Club', backref='owner', lazy=True)
    subscriptions = db.relationship('UserSubscription', backref='user', lazy=True, cascade='all, delete-orphan')

    def set_password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')

    def check_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def has_active_subscription(self):
        """Проверяет, есть ли у пользователя активная подписка"""
        now = datetime.utcnow()
        active_sub = UserSubscription.query.filter(
            UserSubscription.user_id == self.id,
            UserSubscription.is_active == True,
            UserSubscription.end_date > now
        ).first()
        return active_sub is not None
    
    def get_active_subscription(self):
        """Возвращает активную подписку пользователя"""
        now = datetime.utcnow()
        return UserSubscription.query.filter(
            UserSubscription.user_id == self.id,
            UserSubscription.is_active == True,
            UserSubscription.end_date > now
        ).first()


class Club(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    address = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    image = db.Column(db.String(255), nullable=True)  # Путь к изображению
    lat = db.Column(db.Float)
    lng = db.Column(db.Float)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    pcs = db.relationship('PC', backref='club', lazy=True, cascade="all, delete-orphan")
    bookings = db.relationship('Booking', backref='club', lazy=True)


class PC(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    number = db.Column(db.Integer, nullable=False)  # № компьютера
    specs = db.Column(db.String(200))  # например: RTX 4080 + i9
    price_per_hour = db.Column(db.Float, default=150.0)
    is_available = db.Column(db.Boolean, default=True)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    pc_id = db.Column(db.Integer, db.ForeignKey('pc.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    start_time = db.Column(db.DateTime, nullable=False)
    end_time = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(20), default='active')  # active, completed, cancelled
    cancelled_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='bookings')
    pc = db.relationship('PC', backref='bookings')
    
    def is_active(self):
        """Проверяет, является ли бронирование активным (сейчас идет)"""
        from datetime import datetime
        now = datetime.now()
        return self.status == 'active' and self.start_time <= now <= self.end_time
    
    def is_upcoming(self):
        """Проверяет, является ли бронирование предстоящим"""
        from datetime import datetime
        now = datetime.now()
        return self.status == 'active' and self.start_time > now
    
    def is_completed(self):
        """Проверяет, завершено ли бронирование"""
        from datetime import datetime
        now = datetime.now()
        return self.status == 'completed' or (self.status == 'active' and self.end_time < now)
    
    def can_cancel(self):
        """Проверяет, можно ли отменить бронирование (минимум за 1 час до начала)"""
        from datetime import datetime, timedelta
        now = datetime.now()
        min_cancel_time = self.start_time - timedelta(hours=1)
        return self.status == 'active' and now < min_cancel_time
    
    def get_duration_hours(self):
        """Возвращает продолжительность в часах"""
        delta = self.end_time - self.start_time
        return delta.total_seconds() / 3600
    
    def get_total_price(self):
        """Возвращает общую стоимость бронирования"""
        if hasattr(self, 'pc') and self.pc:
            return self.pc.price_per_hour * self.get_duration_hours()
        return 0

class Rating(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    value = db.Column(db.Integer, nullable=False)  # 1–5
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (db.UniqueConstraint('user_id', 'club_id', name='unique_rating'),)
    user = db.relationship('User', backref='ratings')
    club = db.relationship('Club', backref='ratings')


class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    text = db.Column(db.Text, nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship('User', backref='reviews')
    club = db.relationship('Club', backref='reviews')


class Notification(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    owner_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)  # Владелец клуба
    booking_id = db.Column(db.Integer, db.ForeignKey('booking.id'), nullable=False)
    club_id = db.Column(db.Integer, db.ForeignKey('club.id'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    owner = db.relationship('User', backref='notifications')
    booking = db.relationship('Booking', backref='notifications')
    club = db.relationship('Club', backref='notifications')


class Subscription(db.Model):
    """Модель подписки"""
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    price = db.Column(db.Float, nullable=False)
    duration_days = db.Column(db.Integer, nullable=False)  # Длительность в днях
    description = db.Column(db.Text)
    max_clubs = db.Column(db.Integer, default=1)  # Максимальное количество клубов
    features = db.Column(db.Text)  # JSON или текст с описанием возможностей
    is_active = db.Column(db.Boolean, default=True)  # Активна ли подписка для продажи
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user_subscriptions = db.relationship('UserSubscription', backref='subscription', lazy=True)

    def __repr__(self):
        return f'<Subscription {self.name}>'


class UserSubscription(db.Model):
    """Связь пользователя с подпиской"""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    subscription_id = db.Column(db.Integer, db.ForeignKey('subscription.id'), nullable=False)
    start_date = db.Column(db.DateTime, default=datetime.utcnow)
    end_date = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def is_valid(self):
        """Проверяет, действительна ли подписка"""
        now = datetime.utcnow()
        return self.is_active and self.end_date > now

    def __repr__(self):
        return f'<UserSubscription {self.user_id} - {self.subscription_id}>'