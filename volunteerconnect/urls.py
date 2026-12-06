"""
URL configuration for volunteerconnect project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.landing, name='landing'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(template_name='auth/login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('volunteers/', views.volunteers, name='volunteers'),
    path('volunteers/<int:pk>/edit/', views.volunteer_edit, name='volunteer_edit'),
    path('events/', views.events, name='events'),
    path('events/add/', views.event_form, name='event_add'),
    path('events/<int:pk>/edit/', views.event_form, name='event_edit'),
    path('events/<int:pk>/delete/', views.event_delete, name='event_delete'),
    path('shifts/', views.shifts, name='shifts'),
    path('shifts/add/', views.shift_form, name='shift_add'),
    path('shifts/<int:pk>/edit/', views.shift_form, name='shift_edit'),
    path('shifts/<int:pk>/signup/', views.signup_shift, name='shift_signup'),
    path('shifts/<int:pk>/withdraw/', views.withdraw_shift, name='shift_withdraw'),
    path('attendance/', views.attendance, name='attendance'),
    path('attendance/<int:signup_id>/update/', views.update_attendance, name='attendance_update'),
    path('announcements/', views.announcements, name='announcements'),
    path('audit/', views.audit_history, name='audit'),
    path('api/live-data/', views.live_data, name='live_data'),
]
