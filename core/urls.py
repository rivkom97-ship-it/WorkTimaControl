
from django.urls import path
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from . import views

urlpatterns = [
    # Вход и выход
    path(
        "login/",
        auth_views.LoginView.as_view(template_name="core/login.html"),
        name="login",
    ),
    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout",
    ),

    # Главная
    path("", login_required(views.home), name="home"),

    # Сотрудники
    path("employees/", login_required(views.employee_list), name="employees"),
    path("employees/add/", login_required(views.employee_add), name="employee_add"),
    path("employees/<int:employee_id>/", login_required(views.employee_detail), name="employee_detail"),
    path("employees/<int:employee_id>/edit/", login_required(views.employee_edit), name="employee_edit"),
    path("employees/<int:employee_id>/archive/", login_required(views.employee_archive), name="employee_archive"),
    path("employees/<int:employee_id>/restore/", login_required(views.employee_restore), name="employee_restore"),

    # Смены
    path("shifts/", login_required(views.shift_list), name="shifts"),
    path("shifts/add/", login_required(views.shift_add), name="shift_add"),
    path("shifts/<int:record_id>/edit/", login_required(views.shift_edit), name="shift_edit"),

    # Авансы
    path("advances/", login_required(views.advance_list), name="advances"),
    path("advances/add/", login_required(views.advance_add), name="advance_add"),
    path("advances/<int:record_id>/edit/", login_required(views.advance_edit), name="advance_edit"),

    # Выплаты
    path("payments/", login_required(views.payment_list), name="payments"),
    path("payments/add/", login_required(views.payment_add), name="payment_add"),
    path("payments/<int:record_id>/edit/", login_required(views.payment_edit), name="payment_edit"),

    # Удаление записей
    path(
        "records/<str:record_type>/<int:record_id>/delete/",
        login_required(views.record_delete),
        name="record_delete",
    ),

    # Зарплатная ведомость
    path("payroll/", login_required(views.payroll), name="payroll"),

    # Аналитика
    path("analytics/", login_required(views.analytics), name="analytics"),
]
