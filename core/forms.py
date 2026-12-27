from django import forms
from .models import Employee, Shift, Advance, Payment


class EmployeeForm(forms.ModelForm):
    class Meta:
        model = Employee
        fields = ["name", "position", "hourly_rate", "phone", "is_active"]


class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["employee", "work_date", "start_time", "end_time", "lunch_minutes"]
        widgets = {
            "work_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["employee"].queryset = Employee.objects.filter(is_active=True)


class AdvanceForm(forms.ModelForm):
    class Meta:
        model = Advance
        fields = ["employee", "date", "amount", "comment"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}


class PaymentForm(forms.ModelForm):
    class Meta:
        model = Payment
        fields = ["employee", "date", "amount", "comment"]
        widgets = {"date": forms.DateInput(attrs={"type": "date"})}
