from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from datetime import timedelta
from .models import Club, Subscription


def home_view(request):
    """Главная страница"""
    # Показываем только клубы с активной подпиской
    active_clubs = Club.objects.filter(is_active=True)
    
    # Проверяем активность подписки для каждого клуба
    clubs_with_active_subscription = []
    for club in active_clubs:
        if club.is_subscription_active():
            clubs_with_active_subscription.append(club)
    
    context = {
        'clubs': clubs_with_active_subscription,
    }
    return render(request, 'clubs/home.html', context)


def clubs_map_view(request):
    """Страница с картой клубов"""
    # Получаем все клубы с активной подпиской и координатами
    active_clubs = Club.objects.filter(
        is_active=True,
        latitude__isnull=False,
        longitude__isnull=False
    )
    
    clubs_data = []
    for club in active_clubs:
        if club.is_subscription_active():
            clubs_data.append({
                'id': club.id,
                'name': club.name,
                'address': club.address,
                'latitude': club.latitude,
                'longitude': club.longitude,
                'rating': club.rating,
                'phone': club.phone,
            })
    
    context = {
        'clubs': clubs_data,
    }
    return render(request, 'clubs/map.html', context)


def club_detail_view(request, club_id):
    """Детальная страница клуба"""
    club = get_object_or_404(Club, id=club_id, is_active=True)
    
    if not club.is_subscription_active():
        messages.error(request, 'Подписка этого клуба истекла')
        return redirect('home')
    
    context = {
        'club': club,
    }
    return render(request, 'clubs/detail.html', context)


@login_required
def subscription_view(request):
    """Страница покупки подписки"""
    if request.user.role != 'owner':
        messages.error(request, 'Только владельцы клубов могут покупать подписки')
        return redirect('home')
    
    subscriptions = Subscription.objects.all()
    
    if request.method == 'POST':
        subscription_id = request.POST.get('subscription_id')
        subscription = get_object_or_404(Subscription, id=subscription_id)
        
        # Здесь должна быть интеграция с платежной системой
        # Пока просто активируем подписку
        club_id = request.POST.get('club_id')
        if club_id:
            club = get_object_or_404(Club, id=club_id, owner=request.user)
            club.subscription = subscription
            club.subscription_start = timezone.now()
            club.subscription_end = timezone.now() + timedelta(days=subscription.duration_days)
            club.is_active = True
            club.save()
            messages.success(request, f'Подписка "{subscription.name}" успешно активирована!')
            return redirect('profile')
        else:
            messages.error(request, 'Выберите клуб')
    
    # Получаем клубы пользователя
    user_clubs = Club.objects.filter(owner=request.user)
    
    context = {
        'subscriptions': subscriptions,
        'user_clubs': user_clubs,
    }
    return render(request, 'clubs/subscription.html', context)


@login_required
def owner_dashboard_view(request):
    """Админ-панель владельца клуба"""
    if request.user.role != 'owner':
        messages.error(request, 'Доступ запрещен')
        return redirect('home')
    
    from apps.bookings.models import Booking
    
    clubs = Club.objects.filter(owner=request.user)
    bookings = Booking.objects.filter(club__in=clubs).order_by('-date_time')
    
    context = {
        'clubs': clubs,
        'bookings': bookings,
    }
    return render(request, 'clubs/owner_dashboard.html', context)


@login_required
def create_club_view(request):
    """Создание нового клуба"""
    if request.user.role != 'owner':
        messages.error(request, 'Только владельцы могут создавать клубы')
        return redirect('home')
    
    if request.method == 'POST':
        name = request.POST.get('name')
        address = request.POST.get('address')
        description = request.POST.get('description', '')
        phone = request.POST.get('phone', '')
        email = request.POST.get('email', '')
        latitude = request.POST.get('latitude')
        longitude = request.POST.get('longitude')
        
        club = Club.objects.create(
            owner=request.user,
            name=name,
            address=address,
            description=description,
            phone=phone,
            email=email,
            latitude=float(latitude) if latitude else None,
            longitude=float(longitude) if longitude else None,
        )
        messages.success(request, f'Клуб "{club.name}" успешно создан!')
        return redirect('profile')
    
    return render(request, 'clubs/create_club.html')

