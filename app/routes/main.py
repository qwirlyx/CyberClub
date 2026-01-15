from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app.models import Booking, Club, Notification, Subscription, UserSubscription
from app import db, mail
from flask_mail import Message
from datetime import datetime, timedelta

main = Blueprint('main', __name__)

def update_booking_statuses():
    """Автоматически обновляет статусы завершенных бронирований"""
    now = datetime.now()
    completed_bookings = Booking.query.filter(
        Booking.status == 'active',
        Booking.end_time < now
    ).all()
    
    for booking in completed_bookings:
        booking.status = 'completed'
    
    if completed_bookings:
        db.session.commit()

@main.route('/')
def index():
    active_subscription = None
    if current_user.is_authenticated and current_user.role == 'club_owner':
        active_subscription = current_user.get_active_subscription()
    return render_template('index.html', active_subscription=active_subscription)

@main.route('/profile')
@login_required
def profile():
    now = datetime.now()
    
    # Обновляем статусы завершенных бронирований
    update_booking_statuses()
    
    # Получаем все бронирования пользователя
    all_bookings = Booking.query.filter_by(user_id=current_user.id)\
                               .order_by(Booking.start_time.desc()).all()
    
    # Разделяем по статусам
    upcoming_bookings = [b for b in all_bookings if b.is_upcoming()]
    active_bookings = [b for b in all_bookings if b.is_active()]
    completed_bookings = [b for b in all_bookings if b.is_completed() and b.status != 'cancelled']
    cancelled_bookings = [b for b in all_bookings if b.status == 'cancelled']
    
    # Проверяем приближающиеся бронирования (менее чем через 2 часа)
    from datetime import timedelta
    soon_bookings = [b for b in upcoming_bookings 
                    if (b.start_time - now).total_seconds() <= 7200]  # 2 часа = 7200 секунд
    
    my_clubs = Club.query.filter_by(owner_id=current_user.id).all() \
                 if current_user.role == 'club_owner' else []
    
    # Статистика пользователя
    total_spent = sum(b.get_total_price() for b in completed_bookings) if completed_bookings else 0
    total_hours = sum(b.get_duration_hours() for b in completed_bookings) if completed_bookings else 0
    
    # Любимые клубы (по количеству бронирований)
    club_stats = {}
    for booking in completed_bookings:
        club_id = booking.club_id
        if club_id not in club_stats:
            club_stats[club_id] = {
                'club': booking.club,
                'bookings_count': 0,
                'total_spent': 0
            }
        club_stats[club_id]['bookings_count'] += 1
        club_stats[club_id]['total_spent'] += booking.get_total_price()
    
    favorite_clubs = sorted(club_stats.values(), 
                           key=lambda x: x['bookings_count'], 
                           reverse=True)[:3]
    
    return render_template('profile.html', 
                         upcoming_bookings=upcoming_bookings,
                         active_bookings=active_bookings,
                         completed_bookings=completed_bookings,
                         cancelled_bookings=cancelled_bookings,
                         soon_bookings=soon_bookings,
                         clubs=my_clubs,
                         total_spent=total_spent,
                         total_hours=total_hours,
                         favorite_clubs=favorite_clubs,
                         now=now)

@main.route('/booking/<int:booking_id>/cancel', methods=['POST'])
@login_required
def cancel_booking(booking_id):
    booking = Booking.query.get_or_404(booking_id)
    
    # Проверка прав
    if booking.user_id != current_user.id:
        flash('У вас нет прав для отмены этого бронирования', 'danger')
        return redirect(url_for('main.profile'))
    
    # Проверка возможности отмены
    if not booking.can_cancel():
        flash('Бронирование можно отменить только минимум за 1 час до начала', 'danger')
        return redirect(url_for('main.profile'))
    
    if booking.status == 'cancelled':
        flash('Это бронирование уже отменено', 'info')
        return redirect(url_for('main.profile'))
    
    # Отмена бронирования
    booking.status = 'cancelled'
    booking.cancelled_at = datetime.now()
    
    # Создание уведомления для владельца клуба об отмене
    club = Club.query.get(booking.club_id)
    if club and club.owner_id:
        message = f"Отмена бронирования: {current_user.username} отменил бронирование ПК №{booking.pc.number} на {booking.start_time.strftime('%d.%m.%Y %H:%M')}"
        notification = Notification(
            owner_id=club.owner_id,
            booking_id=booking.id,
            club_id=club.id,
            message=message
        )
        db.session.add(notification)
    
    db.session.commit()
    
    flash(f'Бронирование на {booking.start_time.strftime("%d.%m.%Y %H:%M")} успешно отменено', 'success')
    return redirect(url_for('main.profile'))

@main.route('/notification/<int:notification_id>/read', methods=['POST'])
@login_required
def mark_notification_read(notification_id):
    notification = Notification.query.get_or_404(notification_id)
    
    # Проверка прав
    if notification.owner_id != current_user.id:
        flash('У вас нет прав для этого действия', 'danger')
        return redirect(url_for('main.owner_dashboard'))
    
    notification.is_read = True
    db.session.commit()
    
    return redirect(url_for('main.owner_dashboard'))

@main.route('/notifications/read-all', methods=['POST'])
@login_required
def mark_all_notifications_read():
    if current_user.role != 'club_owner':
        flash('Доступ запрещен', 'danger')
        return redirect(url_for('main.profile'))
    
    Notification.query.filter_by(owner_id=current_user.id, is_read=False).update({'is_read': True})
    db.session.commit()
    
    flash('Все уведомления отмечены как прочитанные', 'success')
    return redirect(url_for('main.owner_dashboard'))

@main.route('/profile/edit', methods=['GET', 'POST'])
@login_required
def edit_profile():
    from app.models import User
    
    if request.method == 'POST':
        # Обновление данных профиля
        new_username = request.form.get('username', '').strip()
        new_email = request.form.get('email', '').strip()
        new_password = request.form.get('password', '').strip()
        
        # Проверка уникальности username
        if new_username and new_username != current_user.username:
            existing_user = User.query.filter_by(username=new_username).first()
            if existing_user:
                flash('Пользователь с таким именем уже существует', 'danger')
                return redirect(url_for('main.edit_profile'))
            current_user.username = new_username
        
        # Проверка уникальности email
        if new_email and new_email != current_user.email:
            existing_user = User.query.filter_by(email=new_email).first()
            if existing_user:
                flash('Пользователь с таким email уже существует', 'danger')
                return redirect(url_for('main.edit_profile'))
            current_user.email = new_email
        
        # Смена пароля (если указан)
        if new_password:
            if len(new_password) < 6:
                flash('Пароль должен содержать минимум 6 символов', 'danger')
                return redirect(url_for('main.edit_profile'))
            current_user.set_password(new_password)
        
        db.session.commit()
        flash('Профиль успешно обновлен!', 'success')
        return redirect(url_for('main.profile'))
    
    return render_template('profile_edit.html')

@main.route('/owner/dashboard')
@login_required
def owner_dashboard():
    from app.models import PC
    from datetime import datetime, timedelta
    from sqlalchemy import func
    
    # Проверка роли
    if current_user.role != 'club_owner':
        flash('Доступ запрещен. Только владельцы клубов могут использовать панель управления.', 'danger')
        return redirect(url_for('main.profile'))
    
    now = datetime.now()
    
    # Получаем активную подписку
    active_subscription = current_user.get_active_subscription()
    
    # Получаем все клубы владельца
    my_clubs = Club.query.filter_by(owner_id=current_user.id).all()
    
    if not my_clubs:
        return render_template('owner/dashboard.html', 
                             clubs=[],
                             total_revenue=0,
                             total_bookings=0,
                             active_bookings=0,
                             popular_pcs=[],
                             today_bookings=[],
                             weekly_revenue=0,
                             active_subscription=active_subscription,
                             notifications=[],
                             unread_count=0,
                             bookings_by_date={},
                             recent_bookings=[],
                             now=now)
    
    # Получаем все бронирования для всех клубов владельца
    club_ids = [club.id for club in my_clubs]
    all_bookings = Booking.query.filter(Booking.club_id.in_(club_ids)).all()
    
    # Статистика доходов
    completed_bookings = [b for b in all_bookings if b.status == 'completed']
    total_revenue = sum(b.get_total_price() for b in completed_bookings)
    
    # Доходы за последние 7 дней
    week_ago = now - timedelta(days=7)
    weekly_bookings = [b for b in completed_bookings 
                       if b.end_time >= week_ago]
    weekly_revenue = sum(b.get_total_price() for b in weekly_bookings)
    
    # Активные бронирования
    active_bookings = [b for b in all_bookings 
                      if b.status == 'active' and b.end_time >= now]
    
    # Бронирования на сегодня
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    today_bookings = [b for b in all_bookings 
                     if b.start_time >= today_start and b.start_time < today_end 
                     and b.status != 'cancelled']
    today_bookings.sort(key=lambda x: x.start_time)
    
    # Популярные ПК (по количеству бронирований)
    pc_stats = {}
    for booking in completed_bookings:
        pc_id = booking.pc_id
        if pc_id not in pc_stats:
            pc_stats[pc_id] = {
                'pc': booking.pc,
                'bookings_count': 0,
                'revenue': 0
            }
        pc_stats[pc_id]['bookings_count'] += 1
        pc_stats[pc_id]['revenue'] += booking.get_total_price()
    
    popular_pcs = sorted(pc_stats.values(), 
                        key=lambda x: x['bookings_count'], 
                        reverse=True)[:5]
    
    # Статистика по каждому клубу
    for club in my_clubs:
        club_bookings = [b for b in all_bookings if b.club_id == club.id]
        club.completed_count = len([b for b in club_bookings if b.status == 'completed'])
        club.active_count = len([b for b in club_bookings 
                                if b.status == 'active' and b.end_time >= now])
        club.revenue = sum(b.get_total_price() for b in club_bookings 
                          if b.status == 'completed')
        club.pcs_count = len(club.pcs)
    
    # Бронирования по дням для календаря (последние 30 дней)
    calendar_start = now - timedelta(days=30)
    calendar_bookings = [b for b in all_bookings 
                        if b.start_time >= calendar_start and b.status != 'cancelled']
    
    # Группируем бронирования по дням
    bookings_by_date = {}
    for booking in calendar_bookings:
        date_key = booking.start_time.date()
        if date_key not in bookings_by_date:
            bookings_by_date[date_key] = []
        bookings_by_date[date_key].append(booking)
    
    # Все бронирования для истории (последние 50)
    recent_bookings = sorted(all_bookings, 
                            key=lambda x: x.start_time, 
                            reverse=True)[:50]
    
    # Получаем уведомления для владельца
    # Удаляем старые уведомления (старше 7 дней)
    week_ago = now - timedelta(days=7)
    old_notifications = Notification.query.filter(
        Notification.owner_id == current_user.id,
        Notification.created_at < week_ago
    ).all()
    for notif in old_notifications:
        db.session.delete(notif)
    
    # Получаем актуальные уведомления
    notifications = Notification.query.filter_by(owner_id=current_user.id)\
                                     .order_by(Notification.created_at.desc())\
                                     .limit(50).all()
    
    unread_count = len([n for n in notifications if not n.is_read])
    
    if old_notifications:
        db.session.commit()
    
    # Получаем активную подписку
    active_subscription = current_user.get_active_subscription()
    
    return render_template('owner/dashboard.html',
                         clubs=my_clubs,
                         total_revenue=total_revenue,
                         total_bookings=len(completed_bookings),
                         active_bookings=len(active_bookings),
                         popular_pcs=popular_pcs,
                         today_bookings=today_bookings,
                         weekly_revenue=weekly_revenue,
                         bookings_by_date=bookings_by_date,
                         recent_bookings=recent_bookings,
                         notifications=notifications,
                         unread_count=unread_count,
                         active_subscription=active_subscription,
                         now=now)

# ==================== ПОДПИСКИ ====================
@main.route('/subscriptions')
@login_required
def subscriptions():
    """Страница выбора подписки"""
    if current_user.role != 'club_owner':
        flash('Только владельцы клубов могут приобретать подписки', 'danger')
        return redirect(url_for('main.index'))
    
    # Получаем все доступные подписки
    available_subscriptions = Subscription.query.filter_by(is_active=True).all()
    
    # Получаем активную подписку пользователя
    active_subscription = current_user.get_active_subscription()
    
    now = datetime.utcnow()
    return render_template('subscriptions.html', 
                         subscriptions=available_subscriptions,
                         active_subscription=active_subscription,
                         now=now)

@main.route('/subscriptions/activate/<int:subscription_id>', methods=['POST'])
@login_required
def activate_subscription(subscription_id):
    """Активация подписки (тестовый режим - автоматически)"""
    if current_user.role != 'club_owner':
        flash('Только владельцы клубов могут приобретать подписки', 'danger')
        return redirect(url_for('main.index'))
    
    subscription = Subscription.query.get_or_404(subscription_id)
    
    if not subscription.is_active:
        flash('Эта подписка недоступна', 'danger')
        return redirect(url_for('main.subscriptions'))
    
    # В тестовом режиме автоматически активируем подписку
    # Вычисляем дату окончания
    end_date = datetime.utcnow() + timedelta(days=subscription.duration_days)
    
    # Деактивируем старые подписки пользователя
    old_subscriptions = UserSubscription.query.filter_by(
        user_id=current_user.id,
        is_active=True
    ).all()
    for old_sub in old_subscriptions:
        old_sub.is_active = False
    
    # Создаем новую подписку
    user_subscription = UserSubscription(
        user_id=current_user.id,
        subscription_id=subscription.id,
        start_date=datetime.utcnow(),
        end_date=end_date,
        is_active=True
    )
    
    db.session.add(user_subscription)
    db.session.commit()
    
    flash(f'Подписка "{subscription.name}" успешно активирована! Теперь вы можете создавать клубы.', 'success')
    return redirect(url_for('main.subscriptions'))

# ==================== ОБРАТНАЯ СВЯЗЬ ====================
@main.route('/contact', methods=['POST'])
def contact():
    """Обработка формы обратной связи"""
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip()
    message = request.form.get('message', '').strip()
    
    # Валидация
    if not name or not email or not message:
        flash('Пожалуйста, заполните все поля', 'danger')
        return redirect(url_for('main.index'))
    
    if len(message) < 10:
        flash('Сообщение должно содержать минимум 10 символов', 'danger')
        return redirect(url_for('main.index'))
    
    try:
        # Определяем роль пользователя
        user_role = 'Не авторизован'
        username = 'Не указан'
        if current_user.is_authenticated:
            user_role = 'Владелец клуба' if current_user.role == 'club_owner' else 'Игрок'
            username = current_user.username
        
        # Формируем сообщение для отправки
        subject = f'Вопрос от пользователя: {name}'
        body = f"""
Новое обращение через форму "Вопрос-Ответ"

Имя: {name}
Email: {email}
Пользователь: {username}
Роль: {user_role}

Сообщение:
{message}

---
Это автоматическое сообщение с сайта CyberClub Booking.
"""
        
        # Отправляем email
        msg = Message(
            subject=subject,
            recipients=[current_app.config['CONTACT_EMAIL']],
            body=body,
            reply_to=email
        )
        
        # Логируем попытку отправки (без пароля)
        current_app.logger.info(f'Попытка отправки email на {current_app.config["CONTACT_EMAIL"]}')
        current_app.logger.info(f'SMTP сервер: {current_app.config["MAIL_SERVER"]}:{current_app.config["MAIL_PORT"]}')
        current_app.logger.info(f'TLS: {current_app.config.get("MAIL_USE_TLS", False)}')
        current_app.logger.info(f'SSL: {current_app.config.get("MAIL_USE_SSL", False)}')
        current_app.logger.info(f'Username: {current_app.config["MAIL_USERNAME"]}')
        password_set = bool(current_app.config.get("MAIL_PASSWORD"))
        password_length = len(current_app.config.get("MAIL_PASSWORD", ""))
        current_app.logger.info(f'Password установлен: {"Да" if password_set else "НЕТ!"}')
        current_app.logger.info(f'Длина пароля: {password_length} символов')
        
        # Проверка пароля перед отправкой
        if not password_set or password_length == 0:
            flash('Пароль не установлен в файле .env! Проверьте файл .env в корне проекта.', 'danger')
            return redirect(url_for('main.index'))
        
        mail.send(msg)
        
        flash('Ваше сообщение успешно отправлено! Мы свяжемся с вами в ближайшее время.', 'success')
    except Exception as e:
        error_msg = str(e)
        current_app.logger.error(f'Ошибка отправки email: {error_msg}')
        current_app.logger.error(f'Тип ошибки: {type(e).__name__}')
        import traceback
        current_app.logger.error(f'Трассировка: {traceback.format_exc()}')
        
        # Более информативное сообщение для пользователя
        if 'authentication' in error_msg.lower() or 'password' in error_msg.lower() or '535' in error_msg:
            flash('Ошибка аутентификации. Проверьте правильность пароля в файле .env', 'danger')
        elif 'connection' in error_msg.lower() or 'timeout' in error_msg.lower():
            flash('Ошибка подключения к почтовому серверу. Проверьте интернет-соединение.', 'danger')
        else:
            flash(f'Ошибка отправки: {error_msg[:100]}', 'danger')
    
    return redirect(url_for('main.index'))