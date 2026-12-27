from datetime import date, time
from decimal import Decimal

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
