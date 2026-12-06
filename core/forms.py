from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction
from .models import UserProfile, Volunteer, Event, Zone, Shift, Announcement, Attendance


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    phone = forms.CharField(max_length=30, required=False)
    role = forms.ChoiceField(choices=[
        ('VOLUNTEER', 'Volunteer'),
        ('ORGANIZER', 'Organizer'),
        ('ZONE_LEAD', 'Zone Lead'),
    ])

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'password1', 'password2')

    def __init__(self, *args, allow_admin=False, **kwargs):
        super().__init__(*args, **kwargs)
        if allow_admin:
            self.fields['role'].choices.append(('ADMIN', 'Administrator'))

    def clean_email(self):
        email = self.cleaned_data['email'].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError('An account with this email address already exists.')
        return email

    def save(self, commit=True):
        if not commit:
            user = super().save(commit=False)
            user.email = self.cleaned_data['email']
            user.first_name = self.cleaned_data['first_name']
            user.last_name = self.cleaned_data['last_name']
            return user

        with transaction.atomic():
            user = User.objects.create_user(
                username=self.cleaned_data['username'],
                email=self.cleaned_data['email'],
                password=self.cleaned_data['password1'],
                first_name=self.cleaned_data['first_name'],
                last_name=self.cleaned_data['last_name'],
            )
            UserProfile.objects.create(
                user=user,
                role=self.cleaned_data['role'],
                phone=self.cleaned_data['phone'],
            )
            if self.cleaned_data['role'] == 'VOLUNTEER':
                Volunteer.objects.create(user=user, phone=self.cleaned_data['phone'])
        return user


class VolunteerForm(forms.ModelForm):
    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    class Meta:
        model = Volunteer
        fields = ('zone','phone','skills','availability','status')


class EventForm(forms.ModelForm):
    class Meta:
        model = Event
        fields = ('title','description','location','zone','start_date','end_date')
        widgets = {'start_date':forms.DateInput(attrs={'type':'date'}),'end_date':forms.DateInput(attrs={'type':'date'})}


class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ('event','title','date','start_time','end_time','capacity','lead')
        widgets = {'date':forms.DateInput(attrs={'type':'date'}),'start_time':forms.TimeInput(attrs={'type':'time'}),'end_time':forms.TimeInput(attrs={'type':'time'})}


class AnnouncementForm(forms.ModelForm):
    class Meta:
        model = Announcement
        fields = ('title','body','zone')


class AttendanceForm(forms.ModelForm):
    class Meta:
        model = Attendance
        fields = ('status','notes')
