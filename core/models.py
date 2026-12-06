from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError


class UserProfile(models.Model):
    ROLE_CHOICES = [('VOLUNTEER','Volunteer'),('ORGANIZER','Organizer'),('ZONE_LEAD','Zone Lead'),('ADMIN','Administrator')]
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='VOLUNTEER')
    phone = models.CharField(max_length=30, blank=True)
    availability = models.TextField(blank=True)

    def __str__(self): return f"{self.user.get_full_name() or self.user.username} ({self.get_role_display()})"


class Zone(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    def __str__(self): return self.name


class Volunteer(models.Model):
    STATUS_CHOICES = [('ACTIVE','Active'),('INACTIVE','Inactive'),('PENDING','Pending')]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    zone = models.ForeignKey(Zone, on_delete=models.SET_NULL, null=True, blank=True)
    phone = models.CharField(max_length=30)
    skills = models.TextField(blank=True)
    availability = models.TextField(blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='ACTIVE')
    def __str__(self): return self.user.get_full_name() or self.user.username


class Event(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    location = models.CharField(max_length=200)
    zone = models.ForeignKey(Zone, on_delete=models.PROTECT)
    start_date = models.DateField()
    end_date = models.DateField()
    organizer = models.ForeignKey(User, on_delete=models.PROTECT, related_name='organized_events')
    def clean(self):
        if self.end_date < self.start_date: raise ValidationError({'end_date':'End date cannot be before start date.'})
    def __str__(self): return self.title


class Shift(models.Model):
    event = models.ForeignKey(Event, on_delete=models.CASCADE, related_name='shifts')
    title = models.CharField(max_length=200)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    capacity = models.PositiveIntegerField(default=1)
    lead = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='led_shifts')
    def clean(self):
        if self.end_time <= self.start_time: raise ValidationError({'end_time':'End time must be after start time.'})
        if self.date < self.event.start_date or self.date > self.event.end_date: raise ValidationError({'date':'Shift date must fall within the event date range.'})
    @property
    def signup_count(self): return self.signups.filter(status='CONFIRMED').count()
    @property
    def vacancies(self): return max(0, self.capacity - self.signup_count)
    def __str__(self): return f"{self.title} - {self.date}"


class Signup(models.Model):
    STATUS_CHOICES = [('CONFIRMED','Confirmed'),('WITHDRAWN','Withdrawn'),('WAITLISTED','Waitlisted')]
    shift = models.ForeignKey(Shift, on_delete=models.CASCADE, related_name='signups')
    volunteer = models.ForeignKey(Volunteer, on_delete=models.CASCADE, related_name='signups')
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default='CONFIRMED')
    signed_up_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['shift','volunteer'], condition=models.Q(status='CONFIRMED'), name='unique_confirmed_shift_signup')]
    def __str__(self): return f"{self.volunteer} -> {self.shift}"


class Attendance(models.Model):
    STATUS_CHOICES = [('PRESENT','Present'),('ABSENT','Absent'),('LATE','Late'),('EXCUSED','Excused')]
    signup = models.OneToOneField(Signup, on_delete=models.CASCADE, related_name='attendance')
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    notes = models.TextField(blank=True)
    updated_by = models.ForeignKey(User, on_delete=models.PROTECT)
    updated_at = models.DateTimeField(auto_now=True)


class Announcement(models.Model):
    title = models.CharField(max_length=200)
    body = models.TextField()
    author = models.ForeignKey(User, on_delete=models.CASCADE)
    zone = models.ForeignKey(Zone, on_delete=models.CASCADE, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta: ordering = ['-created_at']


class AuditLog(models.Model):
    action = models.CharField(max_length=100)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    old_state = models.TextField(blank=True)
    new_state = models.TextField(blank=True)
    result = models.CharField(max_length=20, default='SUCCESS')

# Create your models here.
