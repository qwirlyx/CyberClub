from django.db import models
from apps.users.models import User
from apps.clubs.models import Club

class Booking(models.Model):
    client = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    club = models.ForeignKey(Club, on_delete=models.CASCADE, related_name='bookings')
    date_time = models.DateTimeField()
    confirmed = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.client.username} - {self.club.name} ({self.date_time})"
