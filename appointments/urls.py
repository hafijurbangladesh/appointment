from django.urls import path
from . import views

urlpatterns = [
    # Auth
    path('', views.DashboardRedirectView.as_view(), name='dashboard_redirect'),
    path('login', views.LoginView.as_view(), name='login'),
    path('logout', views.LogoutView.as_view(), name='logout'),
    path('register', views.RegisterView.as_view(), name='register'),

    # Client
    path('client/dashboard', views.ClientDashboardView.as_view(), name='client_dashboard'),
    path('client/book', views.ClientBookView.as_view(), name='client_book'),
    path('client/appointments', views.ClientAppointmentsView.as_view(), name='client_appointments'),
    path('client/appointments/<int:pk>/cancel', views.ClientCancelAppointmentView.as_view(), name='client_cancel_appointment'),

    # Staff
    path('staff/dashboard', views.StaffDashboardView.as_view(), name='staff_dashboard'),
    path('staff/appointments', views.StaffAppointmentsView.as_view(), name='staff_appointments'),
    path('staff/appointments/<int:pk>/status', views.StaffUpdateStatusView.as_view(), name='staff_update_status'),

    # Admin
    path('admin-panel/dashboard', views.AdminDashboardView.as_view(), name='admin_dashboard'),
    path('admin-panel/users', views.AdminUsersView.as_view(), name='admin_users'),
    path('admin-panel/users/create-staff', views.AdminCreateStaffView.as_view(), name='admin_create_staff'),
    path('admin-panel/users/create-client', views.AdminCreateClientView.as_view(), name='admin_create_client'),
    path('admin-panel/users/<int:pk>/edit', views.AdminEditUserView.as_view(), name='admin_edit_user'),
    path('admin-panel/users/<int:pk>/delete', views.AdminDeleteUserView.as_view(), name='admin_delete_user'),
    path('admin-panel/appointments', views.AdminAppointmentsView.as_view(), name='admin_appointments'),
    path('admin-panel/appointments/create', views.AdminCreateAppointmentView.as_view(), name='admin_create_appointment'),
    path('admin-panel/appointments/<int:pk>/edit', views.AdminEditAppointmentView.as_view(), name='admin_edit_appointment'),
    path('admin-panel/appointments/<int:pk>/cancel', views.AdminCancelAppointmentView.as_view(), name='admin_cancel_appointment'),
    path('admin-panel/timeslots', views.AdminTimeSlotsView.as_view(), name='admin_timeslots'),
    path('admin-panel/timeslots/create', views.AdminCreateTimeSlotView.as_view(), name='admin_create_timeslot'),
    path('admin-panel/timeslots/<int:pk>/edit', views.AdminEditTimeSlotView.as_view(), name='admin_edit_timeslot'),
    path('admin-panel/timeslots/<int:pk>/delete', views.AdminDeleteTimeSlotView.as_view(), name='admin_delete_timeslot'),
]
