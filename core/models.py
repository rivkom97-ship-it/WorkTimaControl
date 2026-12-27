from django.db import models


class Employee(models.Model):
    name = models.CharField("ФИО сотрудника", max_length=150)
    hourly_rate = models.DecimalField(
        "Ставка за час",
        max_digits=10,
        decimal_places=2
    )
    phone = models.CharField("Телефон", max_length=30, blank=True)
    position = models.CharField("Должность", max_length=100, blank=True)
    is_active = models.BooleanField("Работает", default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = "Сотрудник"
        verbose_name_plural = "Сотрудники"


class Advance(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="advances")
    date = models.DateField("Дата")
    amount = models.DecimalField("Сумма", max_digits=10, decimal_places=2)
    comment = models.CharField("Комментарий", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.name}: аванс {self.amount}"


class Payment(models.Model):
    employee = models.ForeignKey(Employee, on_delete=models.PROTECT, related_name="payments")
    date = models.DateField("Дата")
    amount = models.DecimalField("Сумма", max_digits=10, decimal_places=2)
    comment = models.CharField("Комментарий", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.name}: выплата {self.amount}"


class Shift(models.Model):
    employee = models.ForeignKey(
        Employee,
        on_delete=models.PROTECT,
        related_name="shifts",
        verbose_name="Сотрудник"
    )
    work_date = models.DateField("Дата смены")
    start_time = models.TimeField("Начало смены")
    end_time = models.TimeField("Конец смены")

    duration_minutes = models.PositiveIntegerField(
        "Продолжительность смены", default=0
    )
    lunch_minutes = models.PositiveIntegerField(
        "Обед в минутах", default=0
    )
    paid_minutes = models.PositiveIntegerField(
        "Оплачиваемое время", default=0
    )

    hourly_rate = models.DecimalField(
        "Ставка за час", max_digits=10,
        decimal_places=2, default=0
    )
    salary = models.DecimalField(
        "Заработок", max_digits=10,
        decimal_places=2, default=0
    )

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.employee.name} — {self.work_date}"

    class Meta:
        verbose_name = "Смена"
        verbose_name_plural = "Смены"
        ordering = ["-work_date"]
