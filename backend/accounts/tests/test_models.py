from django.test import TestCase
from ..models import Company, Employee

class CompanyModelTest(TestCase):
    def test_can_create_company(self):
        company = Company.objects.create(name='TestCompany')
        self.assertIsInstance(company, Company)
        self.assertEqual(company.name, 'TestCompany')
        self.assertEqual(company.subscription_plan, 'free')
        self.assertIsNotNone(company.id)
        self.assertIsNotNone(company.created_at)

    def test_subscription_plan_is_one_of_allowed_choices(self):
        company1 = Company.objects.create(
            name="TestCompanyValidPlan",
            subscription_plan="premium",
        )
        self.assertIn(
            company1.subscription_plan,
            ["free", "premium", "enterprise"],
        )

        company2 = Company.objects.create(
            name="TestCompanyInvalidPlan",
            subscription_plan="invalid_plan",
        )
        with self.assertRaises(Exception):
            company2.full_clean()  # this will raise a ValidationError

    def test_company_str_returns_name(self):
        company = Company.objects.create(name='TestCompanyString')
        self.assertEqual(str(company), 'TestCompanyString')
    
    def test_company_name_unique_constraint(self):
        Company.objects.create(name='TestCompanyUniqueName')
        with self.assertRaises(Exception):
            Company.objects.create(name='TestCompanyUniqueName')

    def test_company_ordering_by_name(self):
        Company.objects.create(name='BetaCompany')
        Company.objects.create(name='AlphaCompany')
        companies = Company.objects.all()
        self.assertEqual(companies[0].name, 'AlphaCompany')
        self.assertEqual(companies[1].name, 'BetaCompany')


class EmployeeModelTests(TestCase):
    def setUp(self):
        self.company = Company.objects.create(name="TestEmployee")

    def test_create_user_sets_password_and_default_role(self):
        user = Employee.objects.create_user(
            email="user@test.com",
            first_name="First",
            last_name="Last",
            company=self.company,
            password="StrongPass123",
        )

        self.assertEqual(user.email, "user@test.com")
        self.assertEqual(user.company, self.company)
        self.assertEqual(user.role, "staff")  # default in model
        self.assertNotEqual(user.password, "StrongPass123")  # should be hashed
        self.assertTrue(user.check_password("StrongPass123"))

    def test_create_superuser_has_correct_flags(self):
        admin = Employee.objects.create_superuser(
            email="admin@test.com",
            first_name="Admin",
            last_name="User",
            company=self.company,
            password="AdminPass123",
        )

        self.assertTrue(admin.is_staff)
        self.assertTrue(admin.is_superuser)
        self.assertTrue(admin.is_active)
        self.assertTrue(admin.check_password("AdminPass123"))

    def test_employee_str_includes_email_and_company(self):
        user = Employee.objects.create_user(
            email="user2@test.com",
            first_name="Test",
            last_name="User",
            company=self.company,
            password="Pass12345",
        )
        s = str(user)
        self.assertIn("user2@test.com", s)
        self.assertIn("TestEmployee", s) 

    def test_create_user_requires_email(self):
        with self.assertRaisesMessage(ValueError, "The Email field must exist!"):
            Employee.objects.create_user(
                email="",
                first_name="No",
                last_name="Email",
                company=self.company,
                password="x",
            )