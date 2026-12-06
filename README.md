# VolunteerConnect - Live Shift Planner

VolunteerConnect is a complete Django multi-role volunteer scheduling and live coordination portal.

## Requirements
- Python 3.13+
- Windows PowerShell or any modern terminal

## Setup
```powershell
cd c:\Users\deiva\VolunteerConnect
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python manage.py makemigrations
python manage.py migrate
python manage.py seed
python manage.py runserver
```

Open http://127.0.0.1:8000/

## Demo accounts
All demo accounts use password `DemoPass123!`.

| Username | Role |
|---|---|
| admin | Administrator |
| organizer | Organizer |
| zonelead | Zone Lead |
| volunteer1 ... volunteer8 | Volunteer |

## Registration and roles
Public registration supports Volunteer, Organizer, and Zone Lead roles. Administrator is intentionally not available to anonymous signups to prevent privilege escalation; a staff member can provision an Administrator account through the registration form. Duplicate usernames and case-insensitive duplicate email addresses are rejected with errors shown beside the form fields. Successful registration redirects to the login page.

## Features
- Role-protected registration, login, logout, profiles, and dashboard
- Volunteer search/filter/edit and availability management
- Event CRUD and zone assignment
- Shift CRUD, capacity, vacancies, signup, withdrawal, and overlap validation
- Transactional shift signups that prevent duplicate and concurrent overbooking
- Live dashboard AJAX polling every five seconds with connected, stale, and disconnected states
- Attendance updates and complete audit history
- Zone-targeted and global announcements
- Search/filter support for volunteers, events, and shifts

## Tests
```powershell
python manage.py test core
```

## Assumption
The source workspace contained no attachment, so this implementation follows the full requirements stated in the task. Role and permission boundaries can be adjusted in `core/views.py`.
