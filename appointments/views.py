from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.views import View
from django.views.generic import ListView, CreateView, UpdateView, DeleteView
from django.urls import reverse_lazy
from django.utils import timezone
from django.db.models import Count, Q
from datetime import date

from .models import User, TimeSlot, Appointment
from .forms import (
    ClientRegistrationForm, StaffCreateForm, UserEditForm,
    TimeSlotForm, AppointmentBookForm, AppointmentAdminForm,
    AppointmentStatusForm, DateFilterForm,
)
from .mixins import AdminRequiredMixin, StaffRequiredMixin, ClientRequiredMixin


# ─── Auth Views ───────────────────────────────────────────────────────────────

class LoginView(View):
    template_name = 'login.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard_redirect')
        return render(request, self.template_name, {'form': AuthenticationForm()})

    def post(self, request):
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            return redirect('dashboard_redirect')
        return render(request, self.template_name, {'form': form})


class LogoutView(View):
    def post(self, request):
        logout(request)
        return redirect('login')


class RegisterView(View):
    template_name = 'register.html'

    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard_redirect')
        return render(request, self.template_name, {'form': ClientRegistrationForm()})

    def post(self, request):
        form = ClientRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Account created successfully. Welcome!')
            return redirect('client_dashboard')
        return render(request, self.template_name, {'form': form})


class DashboardRedirectView(View):
    def get(self, request):
        if not request.user.is_authenticated:
            return redirect('login')
        role = request.user.role
        if role == User.ROLE_ADMIN:
            return redirect('admin_dashboard')
        elif role == User.ROLE_STAFF:
            return redirect('staff_dashboard')
        else:
            return redirect('client_dashboard')


# ─── Client Views ─────────────────────────────────────────────────────────────

class ClientDashboardView(ClientRequiredMixin, View):
    def get(self, request):
        today = date.today()
        upcoming = Appointment.objects.filter(
            client=request.user,
            time_slot__date__gte=today,
            status__in=['pending', 'confirmed']
        ).select_related('staff', 'time_slot').order_by('time_slot__date', 'time_slot__start_time')[:5]
        past = Appointment.objects.filter(
            client=request.user,
            time_slot__date__lt=today
        ).select_related('staff', 'time_slot').order_by('-time_slot__date')[:5]
        return render(request, 'client/dashboard.html', {
            'upcoming': upcoming,
            'past': past,
            'today': today,
        })


class ClientAppointmentsView(ClientRequiredMixin, View):
    def get(self, request):
        today = date.today()
        appointments = Appointment.objects.filter(
            client=request.user
        ).select_related('staff', 'time_slot').order_by('-time_slot__date')
        return render(request, 'client/appointments.html', {
            'appointments': appointments,
            'today': today,
        })


class ClientCancelAppointmentView(ClientRequiredMixin, View):
    def post(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk, client=request.user)
        if appt.status == Appointment.STATUS_PENDING:
            appt.status = Appointment.STATUS_CANCELLED
            appt.save()
            appt.time_slot.is_available = True
            appt.time_slot.save()
            messages.success(request, 'Appointment cancelled.')
        else:
            messages.error(request, 'Only pending appointments can be cancelled.')
        return redirect('client_appointments')


class ClientBookView(ClientRequiredMixin, View):
    template_name = 'client/book.html'

    def get(self, request):
        staff_id = request.GET.get('staff')
        selected_date = request.GET.get('date')
        staff_list = User.objects.filter(role=User.ROLE_STAFF, is_active=True)
        slots = TimeSlot.objects.none()
        selected_staff = None
        if staff_id and selected_date:
            slots = TimeSlot.objects.filter(
                staff_id=staff_id,
                date=selected_date,
                is_available=True,
            ).exclude(appointment__isnull=False)
            selected_staff = User.objects.filter(pk=staff_id).first()
        form = AppointmentBookForm(staff_id=staff_id, date=selected_date, client=request.user)
        return render(request, self.template_name, {
            'form': form,
            'staff_list': staff_list,
            'slots': slots,
            'selected_staff_id': staff_id,
            'selected_date': selected_date,
            'selected_staff': selected_staff,
        })

    def post(self, request):
        staff_id = request.POST.get('staff')
        selected_date = request.POST.get('date')
        form = AppointmentBookForm(
            request.POST,
            staff_id=staff_id,
            date=selected_date,
            client=request.user
        )
        if form.is_valid():
            appt = form.save(commit=False)
            appt.client = request.user
            appt.staff = appt.time_slot.staff
            appt.save()
            appt.time_slot.is_available = False
            appt.time_slot.save()
            messages.success(request, 'Appointment booked successfully!')
            return redirect('client_appointments')
        staff_list = User.objects.filter(role=User.ROLE_STAFF, is_active=True)
        slots = TimeSlot.objects.filter(
            staff_id=staff_id, date=selected_date, is_available=True
        ).exclude(appointment__isnull=False) if staff_id and selected_date else TimeSlot.objects.none()
        return render(request, self.template_name, {
            'form': form,
            'staff_list': staff_list,
            'slots': slots,
            'selected_staff_id': staff_id,
            'selected_date': selected_date,
        })


# ─── Staff Views ──────────────────────────────────────────────────────────────

class StaffDashboardView(StaffRequiredMixin, View):
    def get(self, request):
        today = date.today()
        base_qs = Appointment.objects.filter(staff=request.user)

        overall = base_qs.filter(time_slot__date__lte=today).aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            confirmed=Count('id', filter=Q(status='confirmed')),
            completed=Count('id', filter=Q(status='completed')),
            cancelled=Count('id', filter=Q(status='cancelled')),
        )

        today_stats = base_qs.filter(time_slot__date=today).aggregate(
            total=Count('id'),
            pending=Count('id', filter=Q(status='pending')),
            confirmed=Count('id', filter=Q(status='confirmed')),
            completed=Count('id', filter=Q(status='completed')),
        )

        today_appts = base_qs.filter(
            time_slot__date=today
        ).select_related('client', 'time_slot').order_by('time_slot__start_time')

        upcoming = base_qs.filter(
            time_slot__date__gt=today,
            status__in=['pending', 'confirmed']
        ).select_related('client', 'time_slot').order_by('time_slot__date')[:10]

        return render(request, 'staff/dashboard.html', {
            'today_appts': today_appts,
            'upcoming': upcoming,
            'today': today,
            'overall': overall,
            'today_stats': today_stats,
        })


class StaffAppointmentsView(StaffRequiredMixin, View):
    def get(self, request):
        today = date.today()
        appointments = Appointment.objects.filter(
            staff=request.user
        ).select_related('client', 'time_slot').order_by('-time_slot__date')
        return render(request, 'staff/appointments.html', {
            'appointments': appointments,
            'today': today,
            'status_form': AppointmentStatusForm(),
        })


class StaffUpdateStatusView(StaffRequiredMixin, View):
    def post(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk, staff=request.user)
        form = AppointmentStatusForm(request.POST, instance=appt)
        if form.is_valid():
            form.save()
            messages.success(request, 'Status updated.')
        else:
            messages.error(request, 'Invalid status.')
        return redirect('staff_appointments')


# ─── Admin Views ──────────────────────────────────────────────────────────────

class AdminDashboardView(AdminRequiredMixin, View):
    def get(self, request):
        today = date.today()
        stats = {
            'total_users': User.objects.count(),
            'staff_count': User.objects.filter(role=User.ROLE_STAFF).count(),
            'client_count': User.objects.filter(role=User.ROLE_CLIENT).count(),
            'today_appointments': Appointment.objects.filter(time_slot__date=today).count(),
            'pending': Appointment.objects.filter(status=Appointment.STATUS_PENDING).count(),
            'confirmed': Appointment.objects.filter(status=Appointment.STATUS_CONFIRMED).count(),
        }
        recent = Appointment.objects.select_related('client', 'staff', 'time_slot').order_by('-created_at')[:10]
        return render(request, 'admin_panel/dashboard.html', {
            'stats': stats,
            'recent': recent,
            'today': today,
        })


class AdminUsersView(AdminRequiredMixin, View):
    def get(self, request):
        role_filter = request.GET.get('role', '')
        users = User.objects.all().order_by('role', 'username')
        if role_filter:
            users = users.filter(role=role_filter)
        return render(request, 'admin_panel/users.html', {
            'users': users,
            'role_filter': role_filter,
        })


class AdminCreateStaffView(AdminRequiredMixin, View):
    template_name = 'admin_panel/user_form.html'

    def get(self, request):
        return render(request, self.template_name, {'form': StaffCreateForm(), 'action': 'Create Staff'})

    def post(self, request):
        form = StaffCreateForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Staff account created.')
            return redirect('admin_users')
        return render(request, self.template_name, {'form': form, 'action': 'Create Staff'})


class AdminCreateClientView(AdminRequiredMixin, View):
    template_name = 'admin_panel/user_form.html'

    def get(self, request):
        return render(request, self.template_name, {'form': ClientRegistrationForm(), 'action': 'Create Client'})

    def post(self, request):
        form = ClientRegistrationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Client account created.')
            return redirect('admin_users')
        return render(request, self.template_name, {'form': form, 'action': 'Create Client'})


class AdminEditUserView(AdminRequiredMixin, View):
    template_name = 'admin_panel/user_form.html'

    def get(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        return render(request, self.template_name, {
            'form': UserEditForm(instance=user),
            'action': f'Edit {user.username}',
            'edit_user': user,
        })

    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        form = UserEditForm(request.POST, instance=user)
        if form.is_valid():
            form.save()
            messages.success(request, 'User updated.')
            return redirect('admin_users')
        return render(request, self.template_name, {
            'form': form,
            'action': f'Edit {user.username}',
            'edit_user': user,
        })


class AdminDeleteUserView(AdminRequiredMixin, View):
    def post(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        if user == request.user:
            messages.error(request, "You can't delete your own account.")
        else:
            username = user.username
            user.delete()
            messages.success(request, f'User {username} deleted.')
        return redirect('admin_users')


class AdminAppointmentsView(AdminRequiredMixin, View):
    def get(self, request):
        form = DateFilterForm(request.GET or None)
        appointments = Appointment.objects.select_related('client', 'staff', 'time_slot').order_by('-time_slot__date')
        if form.is_valid():
            if form.cleaned_data.get('date'):
                appointments = appointments.filter(time_slot__date=form.cleaned_data['date'])
            if form.cleaned_data.get('staff'):
                appointments = appointments.filter(staff=form.cleaned_data['staff'])
            if form.cleaned_data.get('status'):
                appointments = appointments.filter(status=form.cleaned_data['status'])
        return render(request, 'admin_panel/appointments.html', {
            'appointments': appointments,
            'filter_form': form,
        })


class AdminCreateAppointmentView(AdminRequiredMixin, View):
    template_name = 'admin_panel/appointment_form.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form': AppointmentAdminForm(),
            'action': 'Create Appointment',
        })

    def post(self, request):
        form = AppointmentAdminForm(request.POST)
        if form.is_valid():
            appt = form.save()
            appt.time_slot.is_available = False
            appt.time_slot.save()
            messages.success(request, 'Appointment created.')
            return redirect('admin_appointments')
        return render(request, self.template_name, {
            'form': form,
            'action': 'Create Appointment',
        })


class AdminEditAppointmentView(AdminRequiredMixin, View):
    template_name = 'admin_panel/appointment_form.html'

    def get(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk)
        return render(request, self.template_name, {
            'form': AppointmentAdminForm(instance=appt),
            'action': 'Edit Appointment',
            'appt': appt,
        })

    def post(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk)
        old_slot = appt.time_slot
        form = AppointmentAdminForm(request.POST, instance=appt)
        if form.is_valid():
            updated = form.save()
            if old_slot != updated.time_slot:
                old_slot.is_available = True
                old_slot.save()
                updated.time_slot.is_available = False
                updated.time_slot.save()
            messages.success(request, 'Appointment updated.')
            return redirect('admin_appointments')
        return render(request, self.template_name, {
            'form': form,
            'action': 'Edit Appointment',
            'appt': appt,
        })


class AdminCancelAppointmentView(AdminRequiredMixin, View):
    def post(self, request, pk):
        appt = get_object_or_404(Appointment, pk=pk)
        appt.status = Appointment.STATUS_CANCELLED
        appt.save()
        appt.time_slot.is_available = True
        appt.time_slot.save()
        messages.success(request, 'Appointment cancelled.')
        return redirect('admin_appointments')


class AdminTimeSlotsView(AdminRequiredMixin, View):
    def get(self, request):
        staff_filter = request.GET.get('staff')
        date_filter = request.GET.get('date')
        slots = TimeSlot.objects.select_related('staff').order_by('date', 'start_time')
        if staff_filter:
            slots = slots.filter(staff_id=staff_filter)
        if date_filter:
            slots = slots.filter(date=date_filter)
        staff_list = User.objects.filter(role=User.ROLE_STAFF)
        return render(request, 'admin_panel/timeslots.html', {
            'slots': slots,
            'staff_list': staff_list,
            'staff_filter': staff_filter,
            'date_filter': date_filter,
        })


class AdminCreateTimeSlotView(AdminRequiredMixin, View):
    template_name = 'admin_panel/timeslot_form.html'

    def get(self, request):
        return render(request, self.template_name, {
            'form': TimeSlotForm(),
            'action': 'Create Time Slot',
        })

    def post(self, request):
        form = TimeSlotForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Time slot created.')
            return redirect('admin_timeslots')
        return render(request, self.template_name, {
            'form': form,
            'action': 'Create Time Slot',
        })


class AdminEditTimeSlotView(AdminRequiredMixin, View):
    template_name = 'admin_panel/timeslot_form.html'

    def get(self, request, pk):
        slot = get_object_or_404(TimeSlot, pk=pk)
        return render(request, self.template_name, {
            'form': TimeSlotForm(instance=slot),
            'action': 'Edit Time Slot',
            'slot': slot,
        })

    def post(self, request, pk):
        slot = get_object_or_404(TimeSlot, pk=pk)
        form = TimeSlotForm(request.POST, instance=slot)
        if form.is_valid():
            form.save()
            messages.success(request, 'Time slot updated.')
            return redirect('admin_timeslots')
        return render(request, self.template_name, {
            'form': form,
            'action': 'Edit Time Slot',
            'slot': slot,
        })


class AdminDeleteTimeSlotView(AdminRequiredMixin, View):
    def post(self, request, pk):
        slot = get_object_or_404(TimeSlot, pk=pk)
        slot.delete()
        messages.success(request, 'Time slot deleted.')
        return redirect('admin_timeslots')
