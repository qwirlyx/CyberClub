from django.db import models
from django.utils import timezone
from apps.users.models import User

class Subscription(models.Model):
    """Модель подписки для клуба"""
    name = models.CharField(max_length=100, verbose_name="Название подписки")
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    duration_days = models.IntegerField(verbose_name="Длительность (дней)")
    description = models.TextField(blank=True, verbose_name="Описание")
    
    def __str__(self):
        return f"{self.name} - {self.price} руб."
    
    class Meta:
        verbose_name = "Подписка"
        verbose_name_plural = "Подписки"


class Club(models.Model):
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name='clubs')
    name = models.CharField(max_length=255, verbose_name="Название клуба")
    address = models.CharField(max_length=255, verbose_name="Адрес")
    description = models.TextField(blank=True, verbose_name="Описание")
    rating = models.FloatField(default=0.0, verbose_name="Рейтинг")
    
    # Координаты для Яндекс карт
    latitude = models.FloatField(null=True, blank=True, verbose_name="Широта")
    longitude = models.FloatField(null=True, blank=True, verbose_name="Долгота")
    
    # Контактная информация
    phone = models.CharField(max_length=20, blank=True, verbose_name="Телефон")
    email = models.EmailField(blank=True, verbose_name="Email")
    
    # Изображение
    image = models.ImageField(upload_to='clubs/', blank=True, null=True, verbose_name="Изображение")
    
    # Подписка
    subscription = models.ForeignKey(Subscription, on_delete=models.SET_NULL, null=True, blank=True, related_name='clubs', verbose_name="Подписка")
    subscription_start = models.DateTimeField(null=True, blank=True, verbose_name="Начало подписки")
    subscription_end = models.DateTimeField(null=True, blank=True, verbose_name="Конец подписки")
    is_active = models.BooleanField(default=False, verbose_name="Активен")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
    def is_subscription_active(self):
        """Проверка активности подписки"""
        if not self.subscription or not self.subscription_end:
            return False
        return timezone.now() < self.subscription_end
    
    class Meta:
        verbose_name = "Клуб"
        verbose_name_plural = "Клубы"
