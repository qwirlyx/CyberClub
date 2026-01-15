#!/bin/bash
# Скрипт автоматической настройки Flask приложения на хостинге

echo "=========================================="
echo "Настройка Flask приложения на хостинге"
echo "=========================================="

# Определяем путь к проекту (измените если нужно)
PROJECT_DIR="${1:-$(pwd)}"
cd "$PROJECT_DIR"

echo "Рабочая директория: $PROJECT_DIR"

# Проверка Python
echo ""
echo "Проверка Python..."
if ! command -v python3 &> /dev/null; then
    echo "ОШИБКА: Python3 не найден!"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "Найден: $PYTHON_VERSION"

# Создание виртуального окружения
echo ""
echo "Создание виртуального окружения..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "Виртуальное окружение создано"
else
    echo "Виртуальное окружение уже существует"
fi

# Активация виртуального окружения
echo ""
echo "Активация виртуального окружения..."
source venv/bin/activate

# Обновление pip
echo ""
echo "Обновление pip..."
pip install --upgrade pip

# Установка зависимостей
echo ""
echo "Установка зависимостей из requirements.txt..."
if [ -f "requirements.txt" ]; then
    pip install -r requirements.txt
    echo "Зависимости установлены"
else
    echo "ОШИБКА: Файл requirements.txt не найден!"
    exit 1
fi

# Создание папки uploads если её нет
echo ""
echo "Создание папки uploads..."
mkdir -p uploads/clubs
chmod 755 uploads
chmod 755 uploads/clubs

# Проверка файла .env
echo ""
echo "Проверка файла .env..."
if [ ! -f ".env" ]; then
    echo "ВНИМАНИЕ: Файл .env не найден!"
    echo "Создайте файл .env с настройками:"
    echo "  DATABASE_URL=mysql+pymysql://пользователь:пароль@localhost/база"
    echo "  SECRET_KEY=ваш_секретный_ключ"
else
    echo "Файл .env найден"
fi

# Инициализация базы данных
echo ""
echo "Инициализация базы данных..."
export FLASK_APP=run.py
if flask db upgrade; then
    echo "База данных инициализирована успешно"
else
    echo "ВНИМАНИЕ: Ошибка при инициализации базы данных"
    echo "Проверьте настройки DATABASE_URL в файле .env"
fi

echo ""
echo "=========================================="
echo "Настройка завершена!"
echo "=========================================="
echo ""
echo "Для запуска приложения используйте:"
echo "  source venv/bin/activate"
echo "  gunicorn --bind 0.0.0.0:8000 wsgi:application"
echo ""
echo "Или используйте скрипт start.sh"
