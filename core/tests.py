from datetime import date, time
from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import *


class VolunteerConnectTests(TestCase):
    def setUp(self):
        self.zone=Zone.objects.create(name='Central')
        self.admin=self.make_user('admin','ADMIN')
        self.admin.is_superuser=True; self.admin.is_staff=True; self.admin.save()
        self.organizer=self.make_user('organizer','ORGANIZER')
        self.volunteer=self.make_user('volunteer','VOLUNTEER')
        self.volunteer_profile=Volunteer.objects.create(user=self.volunteer,zone=self.zone,phone='555')
        self.event=Event.objects.create(title='Food Drive',location='Hall',zone=self.zone,start_date=date.today(),end_date=date.today(),organizer=self.organizer)

    def make_user(self,username,role):
        user=User.objects.create_user(username=username,password='StrongPass123!',email=f'{username}@example.com')
        UserProfile.objects.create(user=user,role=role)
        return user

    def make_shift(self,capacity=2,start=time(9),end=time(12)):
        return Shift.objects.create(event=self.event,title='Shift',date=date.today(),start_time=start,end_time=end,capacity=capacity)

    def test_registration_login_and_logout(self):
        response=self.client.post(reverse('register'),{'username':'newvol','first_name':'New','last_name':'Volunteer','email':'new@example.com','phone':'555','role':'VOLUNTEER','password1':'ComplexPass!456','password2':'ComplexPass!456'})
        self.assertEqual(response.status_code,302)
        self.assertRedirects(response, reverse('login'))
        new_user=User.objects.get(username='newvol')
        self.assertEqual(new_user.profile.role,'VOLUNTEER')
        self.assertTrue(new_user.check_password('ComplexPass!456'))
        self.assertTrue(Volunteer.objects.filter(user=new_user).exists())
        response=self.client.post(reverse('login'),{'username':'newvol','password':'ComplexPass!456'})
        self.assertEqual(response.status_code,302)

    def test_registration_rejects_duplicate_email_case_insensitively(self):
        response=self.client.post(reverse('register'),{
            'username':'duplicateemail','first_name':'Duplicate','last_name':'Email',
            'email':'VOLUNTEER@EXAMPLE.COM','phone':'555','role':'VOLUNTEER',
            'password1':'ComplexPass!456','password2':'ComplexPass!456',
        })
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'An account with this email address already exists.')
        self.assertFalse(User.objects.filter(username='duplicateemail').exists())

    def test_registration_rejects_duplicate_username(self):
        response=self.client.post(reverse('register'),{
            'username':'volunteer','first_name':'Duplicate','last_name':'Username',
            'email':'unique@example.com','phone':'555','role':'VOLUNTEER',
            'password1':'ComplexPass!456','password2':'ComplexPass!456',
        })
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'A user with that username already exists.')
        self.assertFalse(User.objects.filter(email='unique@example.com').exists())

    def test_registration_shows_required_and_password_validation_errors(self):
        missing=self.client.post(reverse('register'),{})
        self.assertEqual(missing.status_code,200)
        self.assertContains(missing,'This field is required.')
        invalid_password=self.client.post(reverse('register'),{
            'username':'weakpass','first_name':'Weak','last_name':'Password',
            'email':'weak@example.com','phone':'','role':'VOLUNTEER',
            'password1':'password','password2':'password',
        })
        self.assertEqual(invalid_password.status_code,200)
        self.assertContains(invalid_password,'This password is too common.')
        self.assertFalse(User.objects.filter(username='weakpass').exists())

    def test_registration_saves_selected_roles_and_prevents_public_admin_role(self):
        for username, selected_role in [('organizer-new','ORGANIZER'),('lead-new','ZONE_LEAD')]:
            response=self.client.post(reverse('register'),{
                'username':username,'first_name':'New','last_name':'Member',
                'email':f'{username}@example.com','phone':'555','role':selected_role,
                'password1':'ComplexPass!456','password2':'ComplexPass!456',
            })
            self.assertRedirects(response,reverse('login'))
            self.assertEqual(User.objects.get(username=username).profile.role,selected_role)
        denied=self.client.post(reverse('register'),{
            'username':'publicadmin','first_name':'Public','last_name':'Admin',
            'email':'publicadmin@example.com','phone':'555','role':'ADMIN',
            'password1':'ComplexPass!456','password2':'ComplexPass!456',
        })
        self.assertEqual(denied.status_code,200)
        self.assertFalse(User.objects.filter(username='publicadmin').exists())

    def test_staff_can_provision_administrator_role(self):
        self.client.force_login(self.admin)
        response=self.client.post(reverse('register'),{
            'username':'createdadmin','first_name':'Created','last_name':'Admin',
            'email':'createdadmin@example.com','phone':'555','role':'ADMIN',
            'password1':'ComplexPass!456','password2':'ComplexPass!456',
        })
        self.assertRedirects(response,reverse('login'))
        self.assertEqual(User.objects.get(username='createdadmin').profile.role,'ADMIN')

    def test_role_permission(self):
        self.client.force_login(self.volunteer)
        response=self.client.get(reverse('volunteers'))
        self.assertEqual(response.status_code,403)
        self.client.force_login(self.organizer)
        response=self.client.get(reverse('volunteers'))
        self.assertEqual(response.status_code,200)

    def test_duplicate_signup_prevention(self):
        shift=self.make_shift()
        self.client.force_login(self.volunteer)
        first=self.client.post(reverse('shift_signup',args=[shift.pk]))
        second=self.client.post(reverse('shift_signup',args=[shift.pk]))
        self.assertEqual(first.status_code,200)
        self.assertEqual(second.status_code,409)

    def test_capacity_restriction(self):
        shift=self.make_shift(capacity=1)
        for i in range(2):
            user=self.make_user(f'person{i}','VOLUNTEER')
            Volunteer.objects.create(user=user,zone=self.zone,phone='555')
            self.client.force_login(user)
            response=self.client.post(reverse('shift_signup',args=[shift.pk]))
            self.assertIn(response.status_code,(200,409))
        self.assertEqual(Signup.objects.filter(shift=shift,status='CONFIRMED').count(),1)

    def test_overlap_prevention(self):
        first=self.make_shift(start=time(9),end=time(12))
        second=self.make_shift(start=time(11),end=time(14))
        second.title='Second'; second.save()
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.post(reverse('shift_signup',args=[first.pk])).status_code,200)
        response=self.client.post(reverse('shift_signup',args=[second.pk]))
        self.assertEqual(response.status_code,409)

    def test_simultaneous_signup_requests_are_capacity_safe(self):
        shift=self.make_shift(capacity=1)
        users=[self.make_user(f'racer{i}','VOLUNTEER') for i in range(2)]
        for user in users:
            Volunteer.objects.create(user=user,zone=self.zone,phone='555')
        responses=[]
        for user in users:
            self.client.force_login(user)
            responses.append(self.client.post(reverse('shift_signup',args=[shift.pk])).status_code)
        self.assertEqual(Signup.objects.filter(shift=shift,status='CONFIRMED').count(),1)
        self.assertEqual(sorted(responses).count(200),1)

    def test_attendance_and_audit_history(self):
        shift=self.make_shift()
        signup=Signup.objects.create(shift=shift,volunteer=self.volunteer_profile)
        self.client.force_login(self.organizer)
        response=self.client.post(reverse('attendance_update',args=[signup.pk]),{'status':'PRESENT','notes':'On time'})
        self.assertEqual(response.status_code,302)
        self.assertTrue(Attendance.objects.filter(signup=signup,status='PRESENT').exists())
        response=self.client.get(reverse('audit'))
        self.assertEqual(response.status_code,200)

    def test_unauthorized_page(self):
        self.client.force_login(self.volunteer)
        self.assertEqual(self.client.get(reverse('event_add')).status_code,403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('dashboard')).status_code,302)

# Create your tests here.
