from flask import Flask, send_from_directory
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_mail import Mail
from config import Config
import os

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
login_manager.login_view = 'auth.login'
login_manager.login_message_category = 'info'
bcrypt = Bcrypt()
mail = Mail()

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    mail.init_app(app)
    
    # Создаем папку для загрузки файлов, если её нет
    upload_folder = app.config['UPLOAD_FOLDER']
    if not os.path.exists(upload_folder):
        os.makedirs(upload_folder)
    
    # Маршрут для обслуживания загруженных файлов
    @app.route('/uploads/clubs/<filename>')
    def uploaded_file(filename):
        return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

    # Кастомный фильтр для преобразования переносов строк в <br>
    @app.template_filter('nl2br')
    def nl2br_filter(value):
        """Преобразует переносы строк в HTML теги <br>"""
        if value is None:
            return ''
        return value.replace('\n', '<br>\n')
    
    # Кастомный фильтр для фильтрации матов
    @app.template_filter('filter_bad_words')
    def filter_bad_words_filter(value):
        """Заменяет нецензурные слова на ***"""
        if value is None:
            return ''
        import re
        # Список нецензурных слов (базовый набор)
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
        filtered_text = value
        for pattern in bad_words:
            filtered_text = re.sub(pattern, '***', filtered_text, flags=re.IGNORECASE)
        return filtered_text
    
    # Контекстный процессор для проверки активной подписки
    @app.context_processor
    def inject_subscription_status():
        """Добавляет информацию о подписке во все шаблоны"""
        from flask_login import current_user
        has_active_sub = False
        if current_user.is_authenticated and current_user.role == 'club_owner':
            has_active_sub = current_user.has_active_subscription()
        return dict(has_active_subscription=has_active_sub)

    from app.routes.main import main
    from app.routes.auth import auth
    from app.routes.club import club_bp

    app.register_blueprint(main)
    app.register_blueprint(auth)
    app.register_blueprint(club_bp)

    return app