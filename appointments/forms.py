from django import forms
from django.contrib.auth.forms import UserCreationForm
from .models import User, TimeSlot, Appointment


class ClientRegistrationForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.ROLE_CLIENT
        if commit:
            user.save()
        return user


class StaffCreateForm(UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=True)
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'password1', 'password2']

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.ROLE_STAFF
        if commit:
            user.save()
        return user


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'role', 'is_active']


class TimeSlotForm(forms.ModelForm):
    class Meta:
        model = TimeSlot
        fields = ['staff', 'date', 'start_time', 'end_time', 'is_available']
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date'}),
            'start_time': forms.TimeInput(attrs={'type': 'time'}),
            'end_time': forms.TimeInput(attrs={'type': 'time'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['staff'].queryset = User.objects.filter(role=User.ROLE_STAFF)


class AppointmentBookForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['staff', 'time_slot', 'note']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        self.client = kwargs.pop('client', None)
        staff_id = kwargs.pop('staff_id', None)
        date = kwargs.pop('date', None)
        super().__init__(*args, **kwargs)
        self.fields['staff'].queryset = User.objects.filter(role=User.ROLE_STAFF, is_active=True)
        qs = TimeSlot.objects.filter(is_available=True).exclude(appointment__isnull=False)
        if staff_id:
            qs = qs.filter(staff_id=staff_id)
        if date:
            qs = qs.filter(date=date)
        self.fields['time_slot'].queryset = qs


class AppointmentAdminForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['client', 'staff', 'time_slot', 'status', 'note']
        widgets = {
            'note': forms.Textarea(attrs={'rows': 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['client'].queryset = User.objects.filter(role=User.ROLE_CLIENT)
        self.fields['staff'].queryset = User.objects.filter(role=User.ROLE_STAFF)
        self.fields['time_slot'].queryset = TimeSlot.objects.filter(is_available=True)


class AppointmentStatusForm(forms.ModelForm):
    class Meta:
        model = Appointment
        fields = ['status']


class DateFilterForm(forms.Form):
    date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'})
    )
    staff = forms.ModelChoiceField(
        queryset=User.objects.none(),
        required=False,
        empty_label="All Staff"
    )
    status = forms.ChoiceField(
        choices=[('', 'All Statuses')] + Appointment.STATUS_CHOICES,
        required=False
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['staff'].queryset = User.objects.filter(role=User.ROLE_STAFF)
