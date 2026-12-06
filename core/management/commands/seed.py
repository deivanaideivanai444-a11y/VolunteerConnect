from datetime import timedelta, time
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from core.models import UserProfile, Zone, Volunteer, Event, Shift, Signup, Announcement


class Command(BaseCommand):
    help = 'Create realistic VolunteerConnect demo accounts and data'

    def handle(self, *args, **options):
        for username, role in [('admin','ADMIN'),('organizer','ORGANIZER'),('zonelead','ZONE_LEAD')]:
            user, created = User.objects.get_or_create(username=username, defaults={'first_name':username.title(),'email':f'{username}@volunteerconnect.local','is_staff': role=='ADMIN','is_superuser':role=='ADMIN'})
            user.set_password('DemoPass123!')
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={'role':role,'phone':'555-0100'})
        zones = {}
        for name, desc in [('Northside','Neighborhood outreach'),('Downtown','Central community services'),('Riverside','River cleanup and events')]:
            zones[name], _ = Zone.objects.get_or_create(name=name, defaults={'description':desc})
        for i in range(1,9):
            username=f'volunteer{i}'
            user, _ = User.objects.get_or_create(username=username, defaults={'first_name':f'Volunteer','last_name':str(i),'email':f'{username}@example.com'})
            user.set_password('DemoPass123!')
            user.save()
            UserProfile.objects.update_or_create(user=user, defaults={'role':'VOLUNTEER','phone':f'555-100{i}'})
            Volunteer.objects.update_or_create(user=user, defaults={'zone':zones[list(zones)[(i-1)%3]],'phone':f'555-100{i}','skills':'Logistics, Outreach','availability':'Weekends','status':'ACTIVE'})
        organizer = User.objects.get(username='organizer')
        today = timezone.localdate()
        event_specs = [
            ('Community Food Distribution','Central community food distribution','Riverside Community Center',zones['Downtown']),
            ('Riverside Park Cleanup','Volunteer litter cleanup and planting','Riverside Park',zones['Riverside']),
            ('Northside Health Fair','Health screening and resource fair','Northside Pavilion',zones['Northside']),
        ]
        for title, desc, location, zone in event_specs:
            event, _ = Event.objects.update_or_create(title=title, defaults={'description':desc,'location':location,'zone':zone,'start_date':today,'end_date':today+timedelta(days=7),'organizer':organizer})
            for j in (0,2,4):
                shift, _ = Shift.objects.update_or_create(event=event,title=f'{title} Shift {j//2+1}',defaults={'date':today+timedelta(days=j),'start_time':time(9,0),'end_time':time(13,0),'capacity':5,'lead':User.objects.filter(username='zonelead').first()})
                for volunteer in Volunteer.objects.filter(status='ACTIVE')[:3]:
                    Signup.objects.update_or_create(shift=shift,volunteer=volunteer,defaults={'status':'CONFIRMED'})
        Announcement.objects.get_or_create(title='Welcome to this week of service',defaults={'body':'Please review shift details and arrive 15 minutes early.','author':organizer,'zone':None})
        self.stdout.write(self.style.SUCCESS('Seeded demo users, zones, volunteers, events, shifts, signups, and announcements.'))
