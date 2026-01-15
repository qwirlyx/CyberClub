from flask import Blueprint, render_template, request, flash, redirect, url_for
from flask_login import login_user, logout_user, login_required, current_user
from app.models import User
from app import db, bcrypt

auth = Blueprint('auth', __name__, url_prefix='/auth')

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        if User.query.filter_by(username=username).first():
            flash('Это имя уже занято', 'danger')
        elif User.query.filter_by(email=email).first():
            flash('Этот email уже зарегистрирован', 'danger')
        else:
            user = User(username=username, email=email)
            user.set_password(password)
            user.role = 'club_owner' if request.form.get('is_owner') else 'player'
            db.session.add(user)
            db.session.commit()
            flash('Аккаунт успешно создан! Теперь можно войти', 'success')
            return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = User.query.filter_by(email=request.form['email']).first()
        if user and user.check_password(request.form['password']):
            login_user(user)
            # Убрано уведомление о входе, чтобы не сдвигать экран
            return redirect(url_for('main.index'))
        flash('Неверный email или пароль', 'danger')
    return render_template('auth/login.html')

@auth.route('/logout')
@login_required
def logout():
    logout_user()
    # Убрано уведомление о выходе, чтобы не сдвигать экран
    return redirect(url_for('main.index'))