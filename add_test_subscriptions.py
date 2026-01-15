"""
Скрипт для добавления тестовых подписок в базу данных
Запуск: python add_test_subscriptions.py
"""
from app import create_app, db
from app.models import Subscription

app = create_app()

with app.app_context():
    # Проверяем, есть ли уже подписки
    existing = Subscription.query.first()
    if existing:
        print("Подписки уже существуют в базе данных.")
        print("Существующие подписки:")
        for sub in Subscription.query.all():
            print(f"  - {sub.name}: {sub.price} ₽, {sub.duration_days} дней")
    else:
        # Создаем тестовые подписки
        subscriptions = [
            Subscription(
                name="Базовый",
                price=500.0,
                duration_days=30,
                description="Базовая подписка для начинающих владельцев клубов. Позволяет создать 1 клуб.",
                max_clubs=1,
                is_active=True
            ),
            Subscription(
                name="Стандарт",
                price=1000.0,
                duration_days=30,
                description="Стандартная подписка для активных владельцев. Позволяет создать до 3 клубов.",
                max_clubs=3,
                is_active=True
            ),
            Subscription(
                name="Премиум",
                price=2000.0,
                duration_days=30,
                description="Премиум подписка для профессиональных владельцев. Позволяет создать неограниченное количество клубов.",
                max_clubs=999,
                is_active=True
            ),
        ]
        
        for sub in subscriptions:
            db.session.add(sub)
        
        db.session.commit()
        print("✅ Тестовые подписки успешно добавлены в базу данных!")
        print("\nДобавленные подписки:")
        for sub in subscriptions:
            print(f"  - {sub.name}: {sub.price} ₽, {sub.duration_days} дней, до {sub.max_clubs} клубов")

