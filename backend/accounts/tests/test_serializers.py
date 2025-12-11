# accounts/tests/test_serializers.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError

from rest_framework import serializers

from accounts.models import Company
from accounts.serializers import (
    CompanySerializer,
    EmployeeSerializer,
    RegisterCompanySerializer,
    UpdateProfileSerializer,
    ChangePasswordSerializer,
    LogoutSerializer,
)

Employee = get_user_model()

class CompanySerializerTests(TestCase):
    def test_company_serializer_serializes_all_fields(self):
        company = Company.objects.create(
            name="TestCompany",
            subscription_plan="premium",
        )

        data = CompanySerializer(company).data

        self.assertEqual(data["id"], company.id)
        self.assertEqual(data["name"], "TestCompany")
        self.assertEqual(data["subscription_plan"], "premium")
        self.assertIsNotNone(data["created_at"])


class RegisterCompanySerializerTests(TestCase):
    def test_register_creates_company_and_admin_user(self):
        data = {
            "company_name": "TestCo",
            "first_name": "First",
            "last_name": "Last",
            "email": "user@test.com",
            "password": "StrongPass123",
        }

        serializer = RegisterCompanySerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.email, "user@test.com")
        self.assertEqual(user.first_name, "First")
        self.assertEqual(user.last_name, "Last")
        self.assertEqual(user.role, "admin")
        self.assertIsNotNone(user.company)
        self.assertEqual(user.company.name, "TestCo")
        self.assertTrue(user.check_password("StrongPass123"))

    def test_register_reuses_existing_company(self):
        existing_company = Company.objects.create(name="ExistingCo")

        data = {
            "company_name": "ExistingCo",
            "first_name": "New",
            "last_name": "User",
            "email": "new@test.com",
            "password": "StrongPass123",
        }

        serializer = RegisterCompanySerializer(data=data)
        self.assertTrue(serializer.is_valid(), serializer.errors)

        user = serializer.save()

        self.assertEqual(user.company.id, existing_company.id)
        self.assertEqual(Company.objects.filter(name="ExistingCo").count(), 1)

    def test_register_fails_if_email_not_unique(self):
        company = Company.objects.create(name="TestCo")
        Employee.objects.create_user(
            email="user@test.com",
            first_name="Existing",
            last_name="User",
            company=company,
            password="StrongPass123",
        )

        data = {
            "company_name": "TestCo",
            "first_name": "First",
            "last_name": "Last",
            "email": "user@test.com",
            "password": "StrongPass123",
        }

        serializer = RegisterCompanySerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("email", serializer.errors)

    def test_register_fails_on_short_password(self):
        data = {
            "company_name": "TestCo",
            "first_name": "First",
            "last_name": "Last",
            "email": "user2@test.com",
            "password": "short", 
        }

        serializer = RegisterCompanySerializer(data=data)
        self.assertFalse(serializer.is_valid())
        self.assertIn("password", serializer.errors)


class EmployeeSerializerTests(TestCase):
    def test_employee_serializer_includes_company_name(self):
        company = Company.objects.create(name="SerCo")
        user = Employee.objects.create_user(
            email="user@test.com",
            first_name="First",
            last_name="Last",
            company=company,
            password="StrongPass123",
        )

        data = EmployeeSerializer(user).data

        self.assertEqual(data["email"], "user@test.com")
        self.assertEqual(data["company"], company.name)

    def test_employee_serializer_handles_user_without_company(self):
        user = Employee.objects.create_user(
            email="nocompany@test.com",
            first_name="No",
            last_name="Company",
            company=None,
            password="StrongPass123",
        )

        data = EmployeeSerializer(user).data

        self.assertIn("company", data)
        self.assertIsNone(data["company"])


class ProfileUpdateSerializerTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="ProfileCo")
        self.user = Employee.objects.create_user(
            email="profile@test.com",
            first_name="OldFirst",
            last_name="OldLast",
            company=self.company,
            password="StrongPass123",
        )

    def test_profile_update_allows_partial_first_name(self):
        serializer = UpdateProfileSerializer(
            instance=self.user,
            data={"first_name": "NewFirst"},
            partial=True,
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        self.assertEqual(user.first_name, "NewFirst")
        self.assertEqual(user.last_name, "OldLast")

    def test_profile_update_allows_partial_last_name(self):
        serializer = UpdateProfileSerializer(
            instance=self.user,
            data={"last_name": "NewLast"},
            partial=True,
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)
        user = serializer.save()

        self.assertEqual(user.first_name, "OldFirst")
        self.assertEqual(user.last_name, "NewLast")


class ChangePasswordSerializerTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="PassCo")
        self.user = Employee.objects.create_user(
            email="pass@test.com",
            first_name="First",
            last_name="Last",
            company=self.company,
            password="OldPass123",
        )

        class DummyRequest:
            def __init__(self, user):
                self.user = user

        self.request = DummyRequest(self.user)

    def test_change_password_happy_path(self):
        data = {
            "old_password": "OldPass123",
            "new_password": "NewPass456",
        }
        serializer = ChangePasswordSerializer(
            data=data,
            context={"request": self.request},
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewPass456"))

    def test_change_password_fails_on_wrong_old_password(self):
        data = {
            "old_password": "WrongPass",
            "new_password": "NewPass456",
        }
        serializer = ChangePasswordSerializer(
            data=data,
            context={"request": self.request},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("old_password", serializer.errors)

    def test_change_password_fails_if_old_and_new_are_same(self):
        data = {
            "old_password": "OldPass123",
            "new_password": "OldPass123",
        }
        serializer = ChangePasswordSerializer(
            data=data,
            context={"request": self.request},
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("new_password", serializer.errors)


class LogoutSerializerTests(TestCase):
    def test_logout_serializer_valid_with_refresh(self):
        data = {"refresh": "sometokenstring"}
        serializer = LogoutSerializer(data=data)

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["refresh"], "sometokenstring")

    def test_logout_serializer_requires_refresh(self):
        serializer = LogoutSerializer(data={})
        self.assertFalse(serializer.is_valid())
        self.assertIn("refresh", serializer.errors)
