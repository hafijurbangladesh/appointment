from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    ROLE_ADMIN = 'admin'
    ROLE_STAFF = 'staff'
    ROLE_CLIENT = 'client'
    ROLE_CHOICES = [
        (ROLE_ADMIN, 'Admin'),
        (ROLE_STAFF, 'Staff'),
        (ROLE_CLIENT, 'Client'),
    ]
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default=ROLE_CLIENT)

    def is_admin(self):
        return self.role == self.ROLE_ADMIN

    def is_staff_member(self):
        return self.role == self.ROLE_STAFF

    def is_client(self):
        return self.role == self.ROLE_CLIENT

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"


class TimeSlot(models.Model):
    staff = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='time_slots',
        limit_choices_to={'role': 'staff'}
    )
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    is_available = models.BooleanField(default=True)

    class Meta:
        ordering = ['date', 'start_time']
        unique_together = ['staff', 'date', 'start_time']

    def __str__(self):
        return f"{self.staff.get_full_name() or self.staff.username} — {self.date} {self.start_time}–{self.end_time}"


class Appointment(models.Model):
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    STATUS_COMPLETED = 'completed'
    STATUS_CANCELLED = 'cancelled'
    STATUS_CHOICES = [
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_COMPLETED, 'Completed'),
        (STATUS_CANCELLED, 'Cancelled'),
    ]

    client = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='client_appointments',
        limit_choices_to={'role': 'client'}
    )
    staff = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='staff_appointments',
        limit_choices_to={'role': 'staff'}
    )
    time_slot = models.OneToOneField(
        TimeSlot, on_delete=models.CASCADE, related_name='appointment'
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default=STATUS_PENDING)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.client} → {self.staff} on {self.time_slot.date}"
