from django.contrib import admin
from .models import *

admin.site.register([UserProfile, Zone, Volunteer, Event, Shift, Signup, Attendance, Announcement, AuditLog])

# Register your models here.
