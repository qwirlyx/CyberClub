from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from .models import Booking
from apps.clubs.models import Club


@login_required
def create_booking_view(request, club_id):
    """Создание бронирования"""
    if request.user.role != 'client':
        messages.error(request, 'Только клиенты могут создавать бронирования')
        return redirect('home')
    
    club = get_object_or_404(Club, id=club_id, is_active=True)
    
    if not club.is_subscription_active():
        messages.error(request, 'Подписка этого клуба истекла')
        return redirect('home')
    
    if request.method == 'POST':
        date_time_str = request.POST.get('date_time')
        try:
            date_time = timezone.datetime.fromisoformat(date_time_str.replace('Z', '+00:00'))
        except:
            messages.error(request, 'Неверный формат даты и времени')
            return redirect('club_detail', club_id=club_id)
        
        # Проверяем, что дата в будущем
        if date_time <= timezone.now():
            messages.error(request, 'Нельзя забронировать время в прошлом')
            return redirect('club_detail', club_id=club_id)
        
        booking = Booking.objects.create(
            client=request.user,
            club=club,
            date_time=date_time,
        )
        messages.success(request, f'Бронирование создано! Ожидайте подтверждения от владельца клуба.')
        return redirect('profile')
    
    return render(request, 'bookings/create_booking.html', {'club': club})


@login_required
def confirm_booking_view(request, booking_id):
    """Подтверждение бронирования владельцем"""
    if request.user.role != 'owner':
        messages.error(request, 'Только владельцы могут подтверждать бронирования')
        return redirect('home')
    
    booking = get_object_or_404(Booking, id=booking_id)
    
    if booking.club.owner != request.user:
        messages.error(request, 'Вы не являетесь владельцем этого клуба')
        return redirect('home')
    
    booking.confirmed = True
    booking.save()
    messages.success(request, 'Бронирование подтверждено!')
    return redirect('owner_dashboard')


@login_required
def cancel_booking_view(request, booking_id):
    """Отмена бронирования"""
    booking = get_object_or_404(Booking, id=booking_id)
    
    # Клиент может отменить свое бронирование, владелец может отменить любое бронирование своего клуба
    if request.user.role == 'client' and booking.client != request.user:
        messages.error(request, 'Вы можете отменить только свои бронирования')
        return redirect('home')
    
    if request.user.role == 'owner' and booking.club.owner != request.user:
        messages.error(request, 'Вы можете отменить только бронирования своих клубов')
        return redirect('home')
    
    booking.delete()
    messages.success(request, 'Бронирование отменено')
    
    if request.user.role == 'owner':
        return redirect('owner_dashboard')
    return redirect('profile')

