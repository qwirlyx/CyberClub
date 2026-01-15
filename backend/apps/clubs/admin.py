from django.contrib import admin
from .models import Club, Subscription


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('name', 'price', 'duration_days', 'description')
    list_filter = ('price', 'duration_days')
    search_fields = ('name', 'description')


@admin.register(Club)
class ClubAdmin(admin.ModelAdmin):
    list_display = ('name', 'owner', 'address', 'rating', 'is_active', 'subscription', 'subscription_end')
    list_filter = ('is_active', 'subscription', 'rating')
    search_fields = ('name', 'address', 'owner__username')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        ('Основная информация', {
            'fields': ('owner', 'name', 'address', 'description', 'image')
        }),
        ('Контактная информация', {
            'fields': ('phone', 'email')
        }),
        ('Координаты', {
            'fields': ('latitude', 'longitude')
        }),
        ('Подписка', {
            'fields': ('subscription', 'subscription_start', 'subscription_end', 'is_active')
        }),
        ('Рейтинг', {
            'fields': ('rating',)
        }),
        ('Даты', {
            'fields': ('created_at', 'updated_at')
        }),
    )

