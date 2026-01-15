from flask import Blueprint, render_template, request, flash, redirect, url_for, current_app
from flask_login import login_required, current_user
from app.models import Club, PC, Booking, Rating, Review
from app import db
from werkzeug.utils import secure_filename
import os
from datetime import datetime

club_bp = Blueprint('club', __name__, url_prefix='/club')

def allowed_file(filename):
    """Проверяет, разрешено ли расширение файла"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

# ——— СПИСОК ВСЕХ КЛУБОВ ———
@club_bp.route('/')
def clubs_list():
    from datetime import datetime
    from sqlalchemy import or_, func
    
    # Получаем параметры поиска и фильтров
    search_query = request.args.get('search', '').strip()
    min_rating = request.args.get('min_rating', type=float)
    max_price = request.args.get('max_price', type=float)
    has_free_pcs = request.args.get('has_free_pcs', type=bool)
    sort_by = request.args.get('sort', 'rating')  # rating, price, name
    
    # Базовый запрос
    clubs_query = Club.query
    
    # Поиск по названию и адресу
    if search_query:
        clubs_query = clubs_query.filter(
            or_(
                Club.name.ilike(f'%{search_query}%'),
                Club.address.ilike(f'%{search_query}%')
            )
        )
    
    clubs = clubs_query.all()
    
    # Рассчитываем рейтинг и другую информацию для каждого клуба
    now = datetime.now()
    for club in clubs:
        ratings = [r.value for r in club.ratings]
        if ratings:
            club.avg_rating = sum(ratings) / len(ratings)
            club.ratings_count = len(ratings)
        else:
            club.avg_rating = None
            club.ratings_count = 0
        
        # Рассчитываем минимальную цену и наличие свободных ПК
        if club.pcs:
            prices = [pc.price_per_hour for pc in club.pcs]
            club.min_price = min(prices)
            club.max_price = max(prices)
            
            # Проверяем наличие свободных ПК (ПК без активных бронирований)
            club.has_free_pcs = False
            club.free_pcs_count = 0
            for pc in club.pcs:
                # Проверяем активные бронирования
                active_bookings = [b for b in pc.bookings 
                                  if b.status == 'active' and b.end_time >= now]
                if not active_bookings:
                    club.has_free_pcs = True
                    club.free_pcs_count += 1
        else:
            club.min_price = None
            club.max_price = None
            club.has_free_pcs = False
            club.free_pcs_count = 0
    
    # Применяем фильтры
    filtered_clubs = []
    for club in clubs:
        # Фильтр по рейтингу
        if min_rating is not None:
            if club.avg_rating is None or club.avg_rating < min_rating:
                continue
        
        # Фильтр по цене
        if max_price is not None:
            if club.min_price is None or club.min_price > max_price:
                continue
        
        # Фильтр по наличию свободных ПК
        if has_free_pcs:
            if not club.has_free_pcs:
                continue
        
        filtered_clubs.append(club)
    
    # Сортировка
    if sort_by == 'rating':
        filtered_clubs.sort(key=lambda x: (x.avg_rating if x.avg_rating else 0, x.ratings_count), reverse=True)
    elif sort_by == 'price':
        filtered_clubs.sort(key=lambda x: (x.min_price if x.min_price else float('inf')))
    elif sort_by == 'name':
        filtered_clubs.sort(key=lambda x: x.name.lower())
    
    return render_template('club/list.html', 
                         clubs=filtered_clubs,
                         search_query=search_query,
                         min_rating=min_rating,
                         max_price=max_price,
                         has_free_pcs=has_free_pcs,
                         sort_by=sort_by)

# ——— СОЗДАНИЕ КЛУБА (только для владельцев) ———
@club_bp.route('/create', methods=['GET', 'POST'])
@login_required
def create_club():
    if current_user.role != 'club_owner':
        flash('Только владельцы могут создавать клубы', 'danger')
        return redirect(url_for('main.index'))
    
    # Проверка наличия активной подписки
    if not current_user.has_active_subscription():
        flash('Для создания клуба необходима активная подписка. Пожалуйста, выберите подписку.', 'danger')
        return redirect(url_for('main.subscriptions'))

    if request.method == 'POST':
        # Обработка загрузки изображения
        image_filename = None
        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename != '' and allowed_file(file.filename):
                # Генерируем уникальное имя файла
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = secure_filename(file.filename)
                name, ext = os.path.splitext(filename)
                image_filename = f"{name}_{timestamp}{ext}"
                
                # Сохраняем файл
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], image_filename)
                file.save(file_path)
            elif file and file.filename != '':
                flash('Недопустимый формат файла. Разрешены: PNG, JPG, JPEG, GIF, WEBP', 'danger')
                return render_template('club/create.html')
        
        club = Club(
            name=request.form['name'],
            address=request.form['address'],
            description=request.form['description'],
            image=image_filename,
            lat=float(request.form['lat']) if request.form['lat'] else None,
            lng=float(request.form['lng']) if request.form['lng'] else None,
            owner_id=current_user.id
        )
        db.session.add(club)
        db.session.commit()
        flash('Клуб успешно создан!', 'success')
        return redirect(url_for('club.club_detail', club_id=club.id))

    return render_template('club/create.html')

# ——— СТРАНИЦА ОДНОГО КЛУБА С КАРТОЙ ———
@club_bp.route('/<int:club_id>')
def club_detail(club_id):
    from datetime import datetime
    club = Club.query.get_or_404(club_id)
    pcs = PC.query.filter_by(club_id=club_id).all()
    
    # Добавляем информацию о бронированиях для каждого ПК (только активные)
    now = datetime.now()
    for pc in pcs:
        # Получаем активные бронирования (которые еще не закончились)
        active_bookings = [b for b in pc.bookings 
                          if b.status == 'active' and b.end_time >= now]
        active_bookings.sort(key=lambda x: x.start_time)
        # Присваиваем как атрибут объекта (SQLAlchemy позволяет это)
        setattr(pc, 'active_bookings', active_bookings)
    
    return render_template('club/detail.html', club=club, pcs=pcs, now=now)

# ---------- ДОБАВЛЕНИЕ КОМПЬЮТЕРА (только владелец клуба) ----------
@club_bp.route('/<int:club_id>/add-pc', methods=['GET', 'POST'])
@login_required
def add_pc(club_id):
    club = Club.query.get_or_404(club_id)
    if club.owner_id != current_user.id:
        flash('Вы не владелец этого клуба!', 'danger')
        return redirect(url_for('club.club_detail', club_id=club_id))

    if request.method == 'POST':
        pc = PC(
            number=request.form['number'],
            specs=request.form['specs'],
            price_per_hour=float(request.form['price']),
            club_id=club.id
        )
        db.session.add(pc)
        db.session.commit()
        flash(f'ПК №{pc.number} успешно добавлен!', 'success')
        return redirect(url_for('club.club_detail', club_id=club_id))

    return render_template('club/add_pc.html', club=club)

# ---------- РЕДАКТИРОВАНИЕ ПК (только владелец клуба) ----------
@club_bp.route('/pc/<int:pc_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_pc(pc_id):
    pc = PC.query.get_or_404(pc_id)
    club = Club.query.get_or_404(pc.club_id)
    
    if club.owner_id != current_user.id:
        flash('Вы не владелец этого клуба!', 'danger')
        return redirect(url_for('club.club_detail', club_id=club.id))
    
    if request.method == 'POST':
        pc.number = int(request.form['number'])
        pc.specs = request.form['specs']
        pc.price_per_hour = float(request.form['price'])
        db.session.commit()
        flash(f'ПК №{pc.number} успешно обновлен!', 'success')
        return redirect(url_for('club.club_detail', club_id=club.id))
    
    return render_template('club/edit_pc.html', pc=pc, club=club)

# ---------- УДАЛЕНИЕ ПК (только владелец клуба) ----------
@club_bp.route('/pc/<int:pc_id>/delete', methods=['POST'])
@login_required
def delete_pc(pc_id):
    pc = PC.query.get_or_404(pc_id)
    club = Club.query.get_or_404(pc.club_id)
    
    if club.owner_id != current_user.id:
        flash('Вы не владелец этого клуба!', 'danger')
        return redirect(url_for('club.club_detail', club_id=club.id))
    
    pc_number = pc.number
    db.session.delete(pc)
    db.session.commit()
    flash(f'ПК №{pc_number} успешно удален!', 'success')
    return redirect(url_for('club.club_detail', club_id=club.id))


# ---------- БРОНИРОВАНИЕ ПК ----------
@club_bp.route('/book/<int:pc_id>', methods=['GET', 'POST'])
@login_required
def book_pc(pc_id):
    from datetime import datetime, date
    from app.models import Booking
    
    pc = PC.query.get_or_404(pc_id)
    
    # Владельцы клубов также могут бронировать ПК как в своих, так и в чужих клубах

    # Получаем существующие бронирования для отображения (только активные)
    existing_bookings = Booking.query.filter(
        Booking.pc_id == pc_id,
        Booking.status == 'active',
        Booking.end_time >= datetime.now()
    ).order_by(Booking.start_time).all()

    if request.method == 'POST':
        start_str = request.form['date'] + ' ' + request.form['start_time']
        end_str = request.form['date'] + ' ' + request.form['end_time']
        
        try:
            start_time = datetime.strptime(start_str, '%Y-%m-%d %H:%M')
            end_time = datetime.strptime(end_str, '%Y-%m-%d %H:%M')
        except ValueError:
            flash('Неверный формат даты или времени', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка на прошлое время
        if start_time < datetime.now():
            flash('Нельзя забронировать время в прошлом!', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка корректности времени
        if start_time >= end_time:
            flash('Время окончания должно быть позже времени начала', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

        # Проверка пересечения броней (только активные)
        conflict = Booking.query.filter(
            Booking.pc_id == pc_id,
            Booking.status == 'active',
            Booking.start_time < end_time,
            Booking.end_time > start_time
        ).first()

        if conflict:
            flash('Это время уже занято! Выберите другое время.', 'danger')
            return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())
        
        # Создание бронирования
        booking = Booking(
            user_id=current_user.id,
            pc_id=pc_id,
            club_id=pc.club_id,
            start_time=start_time,
            end_time=end_time,
            status='active'
        )
        db.session.add(booking)
        db.session.flush()  # Получаем ID бронирования
        
        # Создание уведомления для владельца клуба
        from app.models import Notification
        club = Club.query.get(pc.club_id)
        if club and club.owner_id:
            message = f"Новое бронирование: {current_user.username} забронировал ПК №{pc.number} на {start_time.strftime('%d.%m.%Y %H:%M')} - {end_time.strftime('%H:%M')}"
            notification = Notification(
                owner_id=club.owner_id,
                booking_id=booking.id,
                club_id=club.id,
                message=message
            )
            db.session.add(notification)
        
        db.session.commit()
        flash(f'ПК №{pc.number} успешно забронирован на {start_time.strftime("%d.%m.%Y %H:%M")} - {end_time.strftime("%H:%M")}!', 'success')
        return redirect(url_for('club.club_detail', club_id=pc.club_id))

    return render_template('club/book.html', pc=pc, existing_bookings=existing_bookings, today=date.today().isoformat())

# ——— ОСТАВИТЬ ОТЗЫВ И ОЦЕНКУ ———
@club_bp.route('/<int:club_id>/review', methods=['POST'])
@login_required
def leave_review(club_id):
    club = Club.query.get_or_404(club_id)
    
    try:
        rating_value = int(request.form.get('rating', 0))
        if rating_value < 1 or rating_value > 5:
            flash('Оценка должна быть от 1 до 5', 'danger')
            return redirect(url_for('club.club_detail', club_id=club_id))
    except (ValueError, TypeError):
        flash('Неверная оценка', 'danger')
        return redirect(url_for('club.club_detail', club_id=club_id))
    
    text = request.form.get('review_text', '').strip()
    
    # Фильтрация матов в отзыве
    if text:
        import re
        # Список нецензурных слов (базовый набор, можно расширить)
        bad_words = [
            r'\b[бБ][лЛ][яЯ][тТ][ьЬ]?\w*\b',
            r'\b[хХ][уУ][йЙ]\w*\b',
            r'\b[пП][иИ][зЗ][дД]\w*\b',
            r'\b[еЕ][бБ][аА][тТ]\w*\b',
            r'\b[сС][уУ][кК][аА]\w*\b',
            r'\b[гГ][аА][нН][дД][оО][нН]\w*\b',
            r'\b[мМ][уУ][дД][аА][кК]\w*\b',
            r'\b[дД][еЕ][бБ][иИ][лЛ]\w*\b',
            r'\b[пП][иИ][дД][оО][рР]\w*\b',
            r'\b[шШ][лЛ][юЮ][хХ][аА]\w*\b',
        ]
        
        # Заменяем маты на ***
        filtered_text = text
        for pattern in bad_words:
            filtered_text = re.sub(pattern, '***', filtered_text, flags=re.IGNORECASE)

    # Проверяем, не оставлял ли уже оценку
    existing = Rating.query.filter_by(user_id=current_user.id, club_id=club_id).first()
    if existing:
        existing.value = rating_value
    else:
        rating = Rating(value=rating_value, user_id=current_user.id, club_id=club_id)
        db.session.add(rating)

    # Отзыв (можно оставлять много)
    if text:
        review = Review(text=filtered_text, user_id=current_user.id, club_id=club_id)
        db.session.add(review)

    db.session.commit()
    flash('Спасибо за отзыв!', 'success')
    return redirect(url_for('club.club_detail', club_id=club_id))