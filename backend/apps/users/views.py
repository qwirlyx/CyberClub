from django.shortcuts import render, redirect
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_http_methods
from .models import User


def register_view(request):
    """Страница регистрации"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        email = request.POST.get('email')
        password = request.POST.get('password')
        password_confirm = request.POST.get('password_confirm')
        role = request.POST.get('role', 'client')
        
        if password != password_confirm:
            messages.error(request, 'Пароли не совпадают')
            return render(request, 'users/register.html', {'role': role})
        
        if User.objects.filter(username=username).exists():
            messages.error(request, 'Пользователь с таким именем уже существует')
            return render(request, 'users/register.html', {'role': role})
        
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            role=role
        )
        login(request, user)
        messages.success(request, 'Регистрация успешна!')
        return redirect('home')
    
    return render(request, 'users/register.html')


def login_view(request):
    """Страница входа"""
    if request.user.is_authenticated:
        return redirect('home')
    
    if request.method == 'POST':
        username = request.POST.get('username')
        password = request.POST.get('password')
        
        user = authenticate(request, username=username, password=password)
        if user:
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}!')
            return redirect('home')
        else:
            messages.error(request, 'Неверное имя пользователя или пароль')
    
    return render(request, 'users/login.html')


@login_required
def profile_view(request):
    """Страница профиля"""
    user = request.user
    context = {
        'user': user,
    }
    
    if user.role == 'owner':
        from apps.clubs.models import Club
        clubs = Club.objects.filter(owner=user)
        context['clubs'] = clubs
    else:
        from apps.bookings.models import Booking
        bookings = Booking.objects.filter(client=user).order_by('-date_time')
        context['bookings'] = bookings
    
    return render(request, 'users/profile.html', context)

