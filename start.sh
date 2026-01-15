#!/bin/bash
# Скрипт запуска Flask приложения

# Определяем путь к проекту
PROJECT_DIR="${1:-$(pwd)}"
cd "$PROJECT_DIR"

echo "Запуск Flask приложения..."
echo "Директория: $PROJECT_DIR"

# Активация виртуального окружения
if [ -d "venv" ]; then
    source venv/bin/activate
    echo "Виртуальное окружение активировано"
else
    echo "ОШИБКА: Виртуальное окружение не найдено!"
    echo "Сначала выполните: bash setup_hosting.sh"
    exit 1
fi

# Проверка файла .env
if [ ! -f ".env" ]; then
    echo "ВНИМАНИЕ: Файл .env не найден!"
    echo "Приложение может работать некорректно"
fi

# Установка переменной окружения
export FLASK_APP=run.py
export FLASK_ENV=production

# Запуск через Gunicorn
echo ""
echo "Запуск приложения через Gunicorn..."
echo "Приложение будет доступно на порту 8000"
echo "Для остановки нажмите Ctrl+C"
echo ""

gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 120 wsgi:application
