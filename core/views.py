from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db import IntegrityError
from django.db.models import Q, Count
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .forms import RegistrationForm, VolunteerForm, EventForm, ShiftForm, AnnouncementForm, AttendanceForm
from .models import Zone, Volunteer, Event, Shift, Signup, Attendance, Announcement, AuditLog


def role(user):
    return getattr(getattr(user, 'profile', None), 'role', '')


def can_manage(user):
    return user.is_superuser or role(user) in ('ADMIN','ORGANIZER','ZONE_LEAD')


def audit(user, action, old='', new='', result='SUCCESS'):
    AuditLog.objects.create(user=user if user.is_authenticated else None, action=action, old_state=old, new_state=new, result=result)


def landing(request):
    return render(request, 'landing.html')


def register(request):
    if request.method == 'POST':
        form = RegistrationForm(request.POST, allow_admin=request.user.is_staff)
        if form.is_valid():
            try:
                user = form.save()
            except IntegrityError:
                form.add_error(None, 'An account with this username or email already exists. Please review your details.')
            else:
                audit(user, 'REGISTRATION', new=user.username)
                messages.success(request, 'Your account was created. Please log in.')
                return redirect('login')
    else:
        form = RegistrationForm(allow_admin=request.user.is_staff)
    return render(request, 'auth/register.html', {'form': form})


@login_required
def dashboard(request):
    upcoming = Shift.objects.filter(date__gte=timezone.localdate()).select_related('event','event__zone').order_by('date','start_time')
    if role(request.user) == 'ZONE_LEAD' and hasattr(request.user,'profile'):
        zone_ids = Event.objects.filter(zone__in=Zone.objects.all()).values('zone_id')
    context = {
        'upcoming': upcoming[:8],
        'volunteer_count': Volunteer.objects.filter(status='ACTIVE').count(),
        'available_slots': sum(s.vacancies for s in upcoming),
        'assigned_count': Signup.objects.filter(status='CONFIRMED').count(),
        'announcements': Announcement.objects.all()[:5],
        'last_updated': timezone.now(),
    }
    return render(request, 'dashboard.html', context)


@login_required
def volunteers(request):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    qs = Volunteer.objects.select_related('user','zone').all()
    search = request.GET.get('search','')
    zone_id = request.GET.get('zone','')
    status = request.GET.get('status','')
    if search: qs = qs.filter(Q(user__first_name__icontains=search)|Q(user__last_name__icontains=search)|Q(user__username__icontains=search)|Q(skills__icontains=search))
    if zone_id: qs = qs.filter(zone_id=zone_id)
    if status: qs = qs.filter(status=status)
    return render(request, 'volunteers.html', {'volunteers':qs,'zones':Zone.objects.all()})


@login_required
def volunteer_edit(request, pk):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    volunteer = get_object_or_404(Volunteer, pk=pk)
    if request.method == 'POST':
        form = VolunteerForm(request.POST, instance=volunteer)
        if form.is_valid():
            old = f"{volunteer.user.username}|{volunteer.status}"
            obj = form.save()
            obj.user.first_name = form.cleaned_data['first_name']
            obj.user.last_name = form.cleaned_data['last_name']
            obj.user.email = form.cleaned_data['email']
            obj.user.save()
            audit(request.user, 'VOLUNTEER_UPDATE', old, f"{obj.user.username}|{obj.status}")
            messages.success(request, 'Volunteer updated.')
            return redirect('volunteers')
    else:
        form = VolunteerForm(instance=volunteer, initial={'first_name':volunteer.user.first_name,'last_name':volunteer.user.last_name,'email':volunteer.user.email})
    return render(request, 'form.html', {'form':form,'title':'Edit Volunteer'})


@login_required
def events(request):
    qs = Event.objects.select_related('zone','organizer').all()
    search = request.GET.get('search','')
    zone_id = request.GET.get('zone','')
    date = request.GET.get('date','')
    if search: qs = qs.filter(Q(title__icontains=search)|Q(location__icontains=search))
    if zone_id: qs = qs.filter(zone_id=zone_id)
    if date: qs = qs.filter(start_date__lte=date,end_date__gte=date)
    return render(request, 'events.html', {'events':qs,'zones':Zone.objects.all()})


@login_required
def event_form(request, pk=None):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    obj = get_object_or_404(Event, pk=pk) if pk else None
    if request.method == 'POST':
        form = EventForm(request.POST, instance=obj)
        if form.is_valid():
            event = form.save(commit=False)
            event.organizer = obj.organizer if obj else request.user
            event.full_clean()
            event.save()
            audit(request.user, 'EVENT_UPDATE' if obj else 'EVENT_CREATE', new=event.title)
            messages.success(request, 'Event saved.')
            return redirect('events')
    else: form = EventForm(instance=obj)
    return render(request, 'form.html', {'form':form,'title':'Edit Event' if obj else 'Create Event'})


@login_required
def event_delete(request, pk):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    event = get_object_or_404(Event, pk=pk)
    if request.method == 'POST':
        title = event.title
        event.delete()
        audit(request.user, 'EVENT_DELETE', old=title)
        messages.success(request, 'Event deleted.')
    return redirect('events')


@login_required
def shifts(request):
    qs = Shift.objects.select_related('event','event__zone').annotate(confirmed=Count('signups', filter=Q(signups__status='CONFIRMED'))).all()
    search = request.GET.get('search','')
    zone_id = request.GET.get('zone','')
    date = request.GET.get('date','')
    if search: qs = qs.filter(Q(title__icontains=search)|Q(event__title__icontains=search))
    if zone_id: qs = qs.filter(event__zone_id=zone_id)
    if date: qs = qs.filter(date=date)
    return render(request, 'shifts.html', {'shifts':qs,'zones':Zone.objects.all()})


@login_required
def shift_form(request, pk=None):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    obj = get_object_or_404(Shift, pk=pk) if pk else None
    if request.method == 'POST':
        form = ShiftForm(request.POST, instance=obj)
        if form.is_valid():
            shift = form.save(commit=False)
            try:
                shift.full_clean()
            except Exception as exc:
                form.add_error(None, exc)
            else:
                shift.save()
                audit(request.user, 'SHIFT_UPDATE' if obj else 'SHIFT_CREATE', new=shift.title)
                messages.success(request, 'Shift saved.')
                return redirect('shifts')
    else: form = ShiftForm(instance=obj)
    return render(request, 'form.html', {'form':form,'title':'Edit Shift' if obj else 'Create Shift'})


@login_required
@transaction.atomic
def signup_shift(request, pk):
    if request.method != 'POST': return JsonResponse({'error':'Method not allowed.'}, status=405)
    try:
        volunteer = request.user.volunteer
    except Volunteer.DoesNotExist:
        return JsonResponse({'error':'Volunteer profile required.'}, status=403)
    shift = Shift.objects.select_for_update().get(pk=pk)
    existing = Signup.objects.filter(shift=shift, volunteer=volunteer, status='CONFIRMED').exists()
    overlap = Signup.objects.filter(volunteer=volunteer,status='CONFIRMED',shift__date=shift.date).filter(Q(shift__start_time__lt=shift.end_time,shift__end_time__gt=shift.start_time)).exists()
    if existing:
        return JsonResponse({'error':'You are already signed up for this shift.'}, status=409)
    if overlap:
        audit(request.user,'SHIFT_SIGNUP','',shift.title,'REJECTED')
        return JsonResponse({'error':'This shift overlaps another confirmed assignment.'}, status=409)
    if shift.signup_count >= shift.capacity:
        audit(request.user,'SHIFT_SIGNUP','',shift.title,'REJECTED')
        return JsonResponse({'error':'Shift capacity is full.'}, status=409)
    signup = Signup.objects.create(shift=shift, volunteer=volunteer)
    audit(request.user,'SHIFT_SIGNUP','',f"{signup.volunteer} -> {shift.title}")
    return JsonResponse({'success':True,'vacancies':shift.vacancies,'count':shift.signup_count})


@login_required
@transaction.atomic
def withdraw_shift(request, pk):
    if request.method != 'POST': return JsonResponse({'error':'Method not allowed.'}, status=405)
    signup = get_object_or_404(Signup, shift_id=pk, volunteer__user=request.user, status='CONFIRMED')
    shift = signup.shift
    old = f"{signup.volunteer} -> {shift.title}"
    signup.status = 'WITHDRAWN'
    signup.save()
    audit(request.user,'SHIFT_WITHDRAW',old,'WITHDRAWN')
    return JsonResponse({'success':True,'vacancies':shift.vacancies,'count':shift.signup_count})


@login_required
def attendance(request):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    signups = Signup.objects.filter(status='CONFIRMED').select_related('shift','volunteer','volunteer__user')
    shift_id = request.GET.get('shift','')
    if shift_id: signups = signups.filter(shift_id=shift_id)
    return render(request, 'attendance.html', {'signups':signups,'shifts':Shift.objects.all()})


@login_required
def update_attendance(request, signup_id):
    if not can_manage(request.user): return render(request, '403.html', status=403)
    signup = get_object_or_404(Signup, pk=signup_id)
    obj = getattr(signup,'attendance',None)
    if request.method == 'POST':
        form = AttendanceForm(request.POST, instance=obj)
        if form.is_valid():
            attendance = form.save(commit=False)
            attendance.signup = signup
            attendance.updated_by = request.user
            attendance.save()
            audit(request.user,'ATTENDANCE_UPDATE',new=f"{signup.volunteer} {attendance.status}")
            messages.success(request, 'Attendance saved.')
            return redirect('attendance')
    else: form = AttendanceForm(instance=obj)
    return render(request, 'form.html', {'form':form,'title':'Update Attendance'})


@login_required
def announcements(request):
    qs = Announcement.objects.select_related('zone','author').all()
    if role(request.user) == 'VOLUNTEER':
        try: zone = request.user.volunteer.zone
        except Volunteer.DoesNotExist: zone = None
        qs = qs.filter(Q(zone__isnull=True)|Q(zone=zone))
    if request.method == 'POST':
        if not can_manage(request.user): return render(request, '403.html', status=403)
        form = AnnouncementForm(request.POST)
        if form.is_valid():
            obj=form.save(commit=False); obj.author=request.user; obj.save()
            audit(request.user,'ANNOUNCEMENT_CREATE',new=obj.title)
            messages.success(request,'Announcement published.')
            return redirect('announcements')
    else: form = AnnouncementForm()
    return render(request,'announcements.html',{'announcements':qs,'form':form})


@login_required
def audit_history(request):
    if not can_manage(request.user): return render(request,'403.html',status=403)
    return render(request,'audit.html',{'logs':AuditLog.objects.select_related('user').all()[:200]})


@login_required
def live_data(request):
    shifts = list(Shift.objects.filter(date__gte=timezone.localdate()).select_related('event','event__zone').order_by('date','start_time').values('id','title','date','start_time','capacity','event__title'))
    for item in shifts:
        item['assigned'] = Signup.objects.filter(shift_id=item['id'],status='CONFIRMED').count()
        item['vacancies'] = max(0,item['capacity']-item['assigned'])
    return JsonResponse({'timestamp':timezone.now().isoformat(),'volunteer_count':Volunteer.objects.filter(status='ACTIVE').count(),'available_slots':sum(s['vacancies'] for s in shifts),'assigned_count':Signup.objects.filter(status='CONFIRMED').count(),'shifts':shifts})


# Create your views here.
