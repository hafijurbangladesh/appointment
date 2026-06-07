from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import redirect
from django.contrib import messages


class RoleRequiredMixin(LoginRequiredMixin):
    required_role = None

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.required_role and request.user.role != self.required_role:
            messages.error(request, "You don't have permission to access that page.")
            return redirect('dashboard_redirect')
        return super().dispatch(request, *args, **kwargs)


class AdminRequiredMixin(RoleRequiredMixin):
    required_role = 'admin'


class StaffRequiredMixin(RoleRequiredMixin):
    required_role = 'staff'


class ClientRequiredMixin(RoleRequiredMixin):
    required_role = 'client'
