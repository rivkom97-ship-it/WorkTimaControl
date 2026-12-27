import csv
from decimal import Decimal
from datetime import date, datetime, timedelta
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.utils import timezone
from django.db import models
from django.db.models import Sum
from .models import Employee, Shift, Advance, Payment
from .forms import EmployeeForm, ShiftForm, AdvanceForm, PaymentForm


def home(request):
    today = timezone.localdate()
    month_shifts = Shift.objects.filter(
        work_date__year=today.year,
        work_date__month=today.month,
    )
    month_advances = Advance.objects.filter(
        date__year=today.year,
        date__month=today.month,
    )
    month_payments = Payment.objects.filter(
        date__year=today.year,
        date__month=today.month,
    )

    earned_total = Shift.objects.aggregate(total=Sum("salary"))["total"] or Decimal("0")
    advances_total = Advance.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    payments_total = Payment.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0")

    month_earned = month_shifts.aggregate(total=Sum("salary"))["total"] or Decimal("0")
    month_advances_total = month_advances.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    month_payments_total = month_payments.aggregate(total=Sum("amount"))["total"] or Decimal("0")

    return render(request, "core/home.html", {
        "employees_count": Employee.objects.filter(is_active=True).count(),
        "shifts_count": Shift.objects.count(),
        "advances_count": Advance.objects.count(),
        "payments_count": Payment.objects.count(),
        "earned_total": earned_total,
        "advances_total": advances_total,
        "payments_total": payments_total,
        "debt_total": earned_total - advances_total - payments_total,
        "month_earned": month_earned,
        "month_advances": month_advances_total,
        "month_payments": month_payments_total,
        "month_balance": month_earned - month_advances_total - month_payments_total,
        "recent_shifts": Shift.objects.select_related("employee").order_by(
            "-work_date", "-id"
        )[:5],
        "current_month": today.strftime("%m.%Y"),
    })


def employee_list(request):
    search_query = request.GET.get("q", "").strip()
    status = request.GET.get("status", "active")

    employees = Employee.objects.all()
    if search_query:
        employees = employees.filter(
            models.Q(name__icontains=search_query)
            | models.Q(position__icontains=search_query)
            | models.Q(phone__icontains=search_query)
        )

    if status == "active":
        employees = employees.filter(is_active=True)
    elif status == "archived":
        employees = employees.filter(is_active=False)

    employees = employees.order_by("name")

    for employee in employees:
        earned = Shift.objects.filter(
            employee=employee
        ).aggregate(total=Sum("salary"))["total"] or Decimal("0")

        advances = Advance.objects.filter(
            employee=employee
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

        payments = Payment.objects.filter(
            employee=employee
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")

        employee.balance = earned - advances - payments

    return render(request, "core/employees.html", {
        "employees": employees,
        "search_query": search_query,
        "status": status,
    })


def employee_add(request):
    form = EmployeeForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Сотрудник добавлен!")
        return redirect("employees")
    return render(request, "core/employee_form.html", {"form": form, "title": "Добавить сотрудника"})


def employee_edit(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)
    form = EmployeeForm(request.POST or None, instance=employee)
    if form.is_valid():
        form.save()
        return redirect("employees")
    return render(request, "core/employee_form.html", {"form": form, "title": "Изменить сотрудника"})


def employee_archive(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)
    employee.is_active = False
    employee.save()
    return redirect("employees")


def employee_restore(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)
    employee.is_active = True
    employee.save()
    return redirect("employees")


def shift_list(request):
    return render(request, "core/shifts.html", {
        "shifts": Shift.objects.select_related("employee").order_by("-work_date", "-id")
    })


def shift_add(request):
    form = ShiftForm(request.POST or None)
    if form.is_valid():
        shift = form.save(commit=False)
        start = datetime.combine(shift.work_date, shift.start_time)
        end = datetime.combine(shift.work_date, shift.end_time)
        if end <= start:
            end += timedelta(days=1)

        duration = int((end - start).total_seconds() // 60)
        lunch = int(shift.lunch_minutes or 0)

        if duration <= lunch:
            form.add_error("lunch_minutes", "Обед не может быть равен или больше длительности смены.")
        else:
            shift.duration_minutes = duration
            shift.paid_minutes = duration - lunch
            shift.hourly_rate = shift.employee.hourly_rate
            shift.salary = (
                Decimal(shift.paid_minutes) / Decimal(60) * shift.hourly_rate
            ).quantize(Decimal("0.01"))
            shift.save()
            messages.success(request, "Смена добавлена, зарплата рассчитана!")
            return redirect("employee_detail", employee_id=shift.employee_id)

    return render(request, "core/shift_form.html", {"form": form, "title": "Добавить смену"})


def advance_list(request):
    return render(request, "core/advances.html", {
        "records": Advance.objects.select_related("employee").order_by("-date", "-id")
    })


def advance_add(request):
    form = AdvanceForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Аванс записан!")
        return redirect("employee_detail", employee_id=form.instance.employee_id)
    return render(request, "core/money_form.html", {"form": form, "title": "Выдать аванс"})


def payment_list(request):
    return render(request, "core/payments.html", {
        "records": Payment.objects.select_related("employee").order_by("-date", "-id")
    })


def payment_add(request):
    form = PaymentForm(request.POST or None)
    if form.is_valid():
        form.save()
        messages.success(request, "Выплата записана!")
        return redirect("employee_detail", employee_id=form.instance.employee_id)
    return render(request, "core/money_form.html", {"form": form, "title": "Добавить выплату"})


def payroll(request):
    today = timezone.localdate()
    month = request.GET.get("month", today.strftime("%Y-%m"))
    try:
        year, month_num = map(int, month.split("-"))
        if not 1 <= month_num <= 12:
            raise ValueError
        month_start = date(year, month_num, 1)
    except (ValueError, TypeError):
        year, month_num = today.year, today.month
        month = today.strftime("%Y-%m")
        month_start = date(year, month_num, 1)

    if month_num == 12:
        next_month_start = date(year + 1, 1, 1)
    else:
        next_month_start = date(year, month_num + 1, 1)

    rows = []
    totals = {
        "shifts_count": 0,
        "opening_balance": Decimal("0"),
        "earned": Decimal("0"),
        "advances": Decimal("0"),
        "payments": Decimal("0"),
        "closing_balance": Decimal("0"),
    }

    for employee in Employee.objects.all().order_by("name"):
        previous_earned = Shift.objects.filter(
            employee=employee, work_date__lt=month_start
        ).aggregate(total=Sum("salary"))["total"] or Decimal("0")
        previous_advances = Advance.objects.filter(
            employee=employee, date__lt=month_start
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        previous_payments = Payment.objects.filter(
            employee=employee, date__lt=month_start
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        opening_balance = previous_earned - previous_advances - previous_payments

        shifts = Shift.objects.filter(
            employee=employee,
            work_date__gte=month_start,
            work_date__lt=next_month_start,
        )
        advances = Advance.objects.filter(
            employee=employee,
            date__gte=month_start,
            date__lt=next_month_start,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        payments = Payment.objects.filter(
            employee=employee,
            date__gte=month_start,
            date__lt=next_month_start,
        ).aggregate(total=Sum("amount"))["total"] or Decimal("0")
        earned = shifts.aggregate(total=Sum("salary"))["total"] or Decimal("0")
        closing_balance = opening_balance + earned - advances - payments

        row = {
            "employee": employee,
            "shifts_count": shifts.count(),
            "opening_balance": opening_balance,
            "earned": earned,
            "advances": advances,
            "payments": payments,
            "closing_balance": closing_balance,
        }
        rows.append(row)

        for key in totals:
            totals[key] += row[key]

    if request.GET.get("export") == "csv":
        response = HttpResponse(content_type="text/csv; charset=utf-8")
        response["Content-Disposition"] = (
            f'attachment; filename="worktimecontrol-payroll-{year}-{month_num:02d}.csv"'
        )
        response.write("\ufeff")
        writer = csv.writer(response, delimiter=";")
        writer.writerow([
            "Сотрудник",
            "Должность",
            "Смен",
            "Остаток на начало, ₽",
            "Начислено, ₽",
            "Авансы, ₽",
            "Выплаты, ₽",
            "Остаток на конец, ₽",
        ])

        def safe_spreadsheet_text(value):
            value = str(value or "")
            if value.startswith(("=", "+", "-", "@", "\t", "\r")):
                return "'" + value
            return value

        def money(value):
            return f"{value:.2f}"

        for row in rows:
            writer.writerow([
                safe_spreadsheet_text(row["employee"].name),
                safe_spreadsheet_text(row["employee"].position),
                row["shifts_count"],
                money(row["opening_balance"]),
                money(row["earned"]),
                money(row["advances"]),
                money(row["payments"]),
                money(row["closing_balance"]),
            ])
        writer.writerow([
            "ИТОГО",
            "",
            totals["shifts_count"],
            money(totals["opening_balance"]),
            money(totals["earned"]),
            money(totals["advances"]),
            money(totals["payments"]),
            money(totals["closing_balance"]),
        ])
        return response

    return render(request, "core/payroll.html", {
        "rows": rows,
        "month": month,
        "totals": totals,
    })


def employee_detail(request, employee_id):
    employee = get_object_or_404(Employee, id=employee_id)

    shifts = Shift.objects.filter(employee=employee).order_by("-work_date", "-id")
    advances = Advance.objects.filter(employee=employee).order_by("-date", "-id")
    payments = Payment.objects.filter(employee=employee).order_by("-date", "-id")

    earned = shifts.aggregate(total=Sum("salary"))["total"] or Decimal("0")
    paid_minutes_total = shifts.aggregate(total=Sum("paid_minutes"))["total"] or 0
    shifts_count = shifts.count()
    advance_total = advances.aggregate(total=Sum("amount"))["total"] or Decimal("0")
    payment_total = payments.aggregate(total=Sum("amount"))["total"] or Decimal("0")

    return render(request, "core/employee_detail.html", {
        "employee": employee,
        "shifts": shifts,
        "advances": advances,
        "payments": payments,
        "earned": earned,
        "paid_hours_total": Decimal(paid_minutes_total) / Decimal("60"),
        "shifts_count": shifts_count,
        "advance_total": advance_total,
        "payment_total": payment_total,
        "balance": earned - advance_total - payment_total,
    })


# РЕДАКТИРОВАНИЕ И УДАЛЕНИЕ СМЕН, АВАНСОВ И ВЫПЛАТ

def shift_edit(request, record_id):
    record = get_object_or_404(Shift, id=record_id)
    form = ShiftForm(request.POST or None, instance=record)

    if form.is_valid():
        shift = form.save(commit=False)

        start = datetime.combine(shift.work_date, shift.start_time)
        end = datetime.combine(shift.work_date, shift.end_time)

        if end <= start:
            end += timedelta(days=1)

        duration = int((end - start).total_seconds() // 60)
        lunch = int(shift.lunch_minutes or 0)

        if duration <= lunch:
            form.add_error("lunch_minutes", "Обед не может быть равен или больше длительности смены.")
        else:
            shift.duration_minutes = duration
            shift.paid_minutes = duration - lunch
            # Сохраняем ставку, которая была у смены до редактирования
            shift.salary = (
                Decimal(shift.paid_minutes) / Decimal("60") * shift.hourly_rate
            ).quantize(Decimal("0.01"))
            shift.save()
            messages.success(request, "Смена обновлена!")
            return redirect("employee_detail", employee_id=shift.employee_id)

    return render(request, "core/shift_form.html", {
        "form": form,
        "title": "Редактировать смену"
    })


def advance_edit(request, record_id):
    record = get_object_or_404(Advance, id=record_id)
    form = AdvanceForm(request.POST or None, instance=record)

    if form.is_valid():
        advance = form.save()
        messages.success(request, "Аванс обновлён!")
        return redirect("employee_detail", employee_id=advance.employee_id)

    return render(request, "core/money_form.html", {
        "form": form,
        "title": "Редактировать аванс"
    })


def payment_edit(request, record_id):
    record = get_object_or_404(Payment, id=record_id)
    form = PaymentForm(request.POST or None, instance=record)

    if form.is_valid():
        payment = form.save()
        messages.success(request, "Выплата обновлена!")
        return redirect("employee_detail", employee_id=payment.employee_id)

    return render(request, "core/money_form.html", {
        "form": form,
        "title": "Редактировать выплату"
    })


def record_delete(request, record_type, record_id):
    models = {
        "shift": Shift,
        "advance": Advance,
        "payment": Payment,
    }

    model = models.get(record_type)
    if model is None:
        return redirect("home")

    record = get_object_or_404(model, id=record_id)
    employee_id = record.employee_id

    if request.method == "POST":
        record.delete()
        messages.success(request, "Запись удалена. Остаток пересчитан!")
        return redirect("employee_detail", employee_id=employee_id)

    return render(request, "core/record_confirm.html", {
        "record": record,
        "record_type": record_type,
        "employee": record.employee,
    })
