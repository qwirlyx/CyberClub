from django.contrib import admin
from .models import Booking


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('club', 'client', 'date_time', 'confirmed')
    list_filter = ('confirmed', 'date_time', 'club')
    search_fields = ('club__name', 'client__username')
    date_hierarchy = 'date_time'

