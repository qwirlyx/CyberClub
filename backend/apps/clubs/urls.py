from django.urls import path
from . import views

app_name = 'clubs'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('map/', views.clubs_map_view, name='clubs_map'),
    path('clubs/<int:club_id>/', views.club_detail_view, name='club_detail'),
    path('subscription/', views.subscription_view, name='subscription'),
    path('create-club/', views.create_club_view, name='create_club'),
    path('owner-dashboard/', views.owner_dashboard_view, name='owner_dashboard'),
]

