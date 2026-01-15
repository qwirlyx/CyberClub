import os
from dotenv import load_dotenv

load_dotenv()

# Получаем путь к корневой директории проекта
basedir = os.path.abspath(os.path.dirname(__file__))

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'super-secret-key-2025'
    # Для хостинга используйте MySQL/PostgreSQL, для локальной разработки - SQLite
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///cyberclub.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Настройки для загрузки файлов
    UPLOAD_FOLDER = os.path.join(basedir, 'uploads', 'clubs')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # Максимальный размер файла: 16MB
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    
    # Настройки почты
    # По умолчанию используется Brevo (бывший Sendinblue) - самый простой вариант
    # Можно изменить настройки в файле .env для других сервисов
    MAIL_SERVER = os.environ.get('MAIL_SERVER') or 'smtp-relay.brevo.com'
    MAIL_PORT = int(os.environ.get('MAIL_PORT') or 587)
    MAIL_USE_TLS = os.environ.get('MAIL_USE_TLS', 'true').lower() in ['true', 'on', '1']
    MAIL_USE_SSL = os.environ.get('MAIL_USE_SSL', 'false').lower() in ['true', 'on', '1']
    MAIL_USERNAME = os.environ.get('MAIL_USERNAME') or 'cisco.ivan.05@mail.ru'
    MAIL_PASSWORD = os.environ.get('MAIL_PASSWORD') or ''
    MAIL_DEFAULT_SENDER = os.environ.get('MAIL_DEFAULT_SENDER') or 'cisco.ivan.05@mail.ru'
    CONTACT_EMAIL = os.environ.get('CONTACT_EMAIL') or 'cisco.ivan.05@mail.ru'