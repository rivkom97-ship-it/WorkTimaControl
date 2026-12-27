from datetime import date, time
from decimal import Decimal
import csv
from io import StringIO

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import Advance, Employee, Payment, Shift


class DashboardTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="tester", password="test-password")
        self.client.force_login(user)
        self.employee = Employee.objects.create(
            name="Тестовый сотрудник",
            hourly_rate=Decimal("500.00"),
        )

    def test_dashboard_shows_financial_totals(self):
        Shift.objects.create(
            employee=self.employee,
            work_date=date(2026, 12, 10),
            start_time=time(9, 0),
            end_time=time(17, 0),
            duration_minutes=480,
            lunch_minutes=60,
            paid_minutes=420,
            hourly_rate=Decimal("500.00"),
            salary=Decimal("3500.00"),
        )
        Advance.objects.create(
            employee=self.employee,
            date=date(2026, 12, 11),
            amount=Decimal("500.00"),
        )
        Payment.objects.create(
            employee=self.employee,
            date=date(2026, 12, 12),
            amount=Decimal("1000.00"),
        )

        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["earned_total"], Decimal("3500.00"))
        self.assertEqual(response.context["advances_total"], Decimal("500.00"))
        self.assertEqual(response.context["payments_total"], Decimal("1000.00"))
        self.assertEqual(response.context["debt_total"], Decimal("2000.00"))
        self.assertContains(response, "Остаток к выплате")
        self.assertContains(response, "Последние смены")

    def test_empty_dashboard_has_zero_totals(self):
        response = self.client.get(reverse("home"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["debt_total"], Decimal("0"))


class EmployeeDirectoryTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="directory-user", password="test-password")
        self.client.force_login(user)
        self.worker = Employee.objects.create(
            name="Иван Петров",
            position="Сварщик",
            hourly_rate=Decimal("650.00"),
            phone="+79990000000",
        )
        self.archived_worker = Employee.objects.create(
            name="Пётр Иванов",
            position="Монтажник",
            hourly_rate=Decimal("600.00"),
            is_active=False,
        )

    def test_employee_search_finds_position(self):
        response = self.client.get(reverse("employees"), {"q": "Сварщик", "status": "all"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Иван Петров")
        self.assertNotContains(response, "Пётр Иванов")

    def test_employee_status_filter_shows_archive(self):
        response = self.client.get(reverse("employees"), {"status": "archived"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Пётр Иванов")
        self.assertNotContains(response, "Иван Петров")

    def test_employee_detail_shows_work_statistics(self):
        Shift.objects.create(
            employee=self.worker,
            work_date=date(2026, 12, 20),
            start_time=time(9, 0),
            end_time=time(18, 0),
            duration_minutes=540,
            lunch_minutes=60,
            paid_minutes=480,
            hourly_rate=Decimal("650.00"),
            salary=Decimal("5200.00"),
        )

        response = self.client.get(reverse("employee_detail", args=[self.worker.id]))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["shifts_count"], 1)
        self.assertEqual(response.context["paid_hours_total"], Decimal("8"))
        self.assertContains(response, "Сварщик")


class PayrollTests(TestCase):
    def setUp(self):
        user = User.objects.create_user(username="payroll-user", password="test-password")
        self.client.force_login(user)
        self.employee = Employee.objects.create(
            name="Иван Петров",
            position="Сварщик",
            hourly_rate=Decimal("500.00"),
        )

    def add_shift(self, work_date, salary):
        return Shift.objects.create(
            employee=self.employee,
            work_date=work_date,
            start_time=time(9, 0),
            end_time=time(17, 0),
            duration_minutes=480,
            lunch_minutes=60,
            paid_minutes=420,
            hourly_rate=Decimal("500.00"),
            salary=Decimal(salary),
        )

    def test_payroll_calculates_opening_and_closing_balances(self):
        self.add_shift(date(2026, 11, 30), "3000.00")
        Advance.objects.create(
            employee=self.employee,
            date=date(2026, 11, 30),
            amount=Decimal("500.00"),
        )
        Payment.objects.create(
            employee=self.employee,
            date=date(2026, 11, 30),
            amount=Decimal("1000.00"),
        )
        self.add_shift(date(2026, 12, 10), "3500.00")
        Advance.objects.create(
            employee=self.employee,
            date=date(2026, 12, 11),
            amount=Decimal("500.00"),
        )
        Payment.objects.create(
            employee=self.employee,
            date=date(2026, 12, 12),
            amount=Decimal("1000.00"),
        )

        response = self.client.get(reverse("payroll"), {"month": "2026-12"})

        self.assertEqual(response.status_code, 200)
        row = response.context["rows"][0]
        self.assertEqual(row["opening_balance"], Decimal("1500.00"))
        self.assertEqual(row["earned"], Decimal("3500.00"))
        self.assertEqual(row["closing_balance"], Decimal("3500.00"))
        self.assertEqual(response.context["totals"]["closing_balance"], Decimal("3500.00"))
        self.assertContains(response, "Скачать CSV для Excel")

    def test_payroll_csv_export_contains_month_and_totals(self):
        self.add_shift(date(2026, 12, 10), "3500.00")

        response = self.client.get(
            reverse("payroll"),
            {"month": "2026-12", "export": "csv"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertIn("worktimecontrol-payroll-2026-12.csv", response["Content-Disposition"])
        content = response.content.decode("utf-8-sig")
        rows = list(csv.reader(StringIO(content), delimiter=";"))
        self.assertEqual(rows[1][0], "Иван Петров")
        self.assertEqual(rows[1][4], "3500.00")
        self.assertEqual(rows[-1][0], "ИТОГО")
        self.assertEqual(rows[-1][4], "3500.00")
