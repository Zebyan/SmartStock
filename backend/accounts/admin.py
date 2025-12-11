from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import Company, Employee

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ('name', 'subscription_plan', 'created_at')
    search_fields = ('name',)
    list_filter = ('subscription_plan',)


@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ('email', 'first_name', 'last_name', 'company', 'role')
    list_filter = ('company', 'first_name', 'last_name', 'role')

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "company", "role")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "first_name", "last_name", "company", "role", "password1", "password2"),
        }),
    )

    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)