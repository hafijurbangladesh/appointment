# Appointment Management System

A Django-based appointment booking system with three roles: Admin, Staff, and Client.

## Tech Stack
- **Backend**: Python Django 4.2
- **Frontend**: Tailwind CSS via CDN (no build step)
- **Database**: PostgreSQL

---

## Setup

### 1. Create and activate a virtual environment
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Mac/Linux
source venv/bin/activate
```

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure environment variables
```bash
cp .env.example .env
# Edit .env with your PostgreSQL credentials and a secret key
```

### 4. Create the PostgreSQL database
```sql
CREATE DATABASE appointment_db;
```

### 5. Run migrations
```bash
python manage.py migrate
```

### 6. Create a superuser (Admin)
```bash
python manage.py createsuperuser
```
After creating the superuser, log in to `/django-admin/` and set the user's `role` to `admin`.

**Or** use the Django shell:
```bash
python manage.py shell
```
```python
from appointments.models import User
u = User.objects.get(username='your_username')
u.role = 'admin'
u.save()
```

### 7. Run the development server
```bash
python manage.py runserver
```

Visit `http://127.0.0.1:8000/`

---

## URLs

| URL | Description |
|-----|-------------|
| `/login` | Login page |
| `/logout` | Logout |
| `/register` | Client self-registration |
| `/client/dashboard` | Client dashboard |
| `/client/book` | Book an appointment |
| `/client/appointments` | View own appointments |
| `/staff/dashboard` | Staff dashboard |
| `/staff/appointments` | Staff appointment list |
| `/admin-panel/dashboard` | Admin dashboard |
| `/admin-panel/users` | Manage users |
| `/admin-panel/appointments` | Manage all appointments |
| `/admin-panel/timeslots` | Manage time slots |
| `/django-admin/` | Django built-in admin |

---

## User Roles

- **Admin**: Created via `createsuperuser` + set role in shell or django-admin. Full access to all areas.
- **Staff**: Created by Admin via `/admin-panel/users`. Can view/update their appointments.
- **Client**: Self-registers at `/register` or created by Admin. Can book and cancel appointments.

---

## Typical Workflow

1. Admin logs in → creates Staff accounts → creates Time Slots for each staff member
2. Client registers → browses available slots → books appointment
3. Staff logs in → views their schedule → marks appointments as Confirmed / Completed
4. Admin monitors all activity via the dashboard
