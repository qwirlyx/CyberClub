from django.urls import path
from . import views

app_name = 'bookings'

urlpatterns = [
    path('clubs/<int:club_id>/book/', views.create_booking_view, name='create_booking'),
    path('bookings/<int:booking_id>/confirm/', views.confirm_booking_view, name='confirm_booking'),
    path('bookings/<int:booking_id>/cancel/', views.cancel_booking_view, name='cancel_booking'),
]

