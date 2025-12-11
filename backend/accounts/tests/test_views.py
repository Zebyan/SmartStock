from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework import status
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken
from accounts.models import Company

Employee = get_user_model()

class RegisterViewTests(APITestCase): 
    def setUp(self):
        self.register_url = '/api/auth/register/'
        self.valid_payload = {
            'company_name': 'Test Company',
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'john.doe@example.com',
            'password': 'StrongPass123',
        }
        self.invalid_payload = {
            'company_name': 'Another Company',
            'first_name': 'John',
            'last_name': 'Doe',
            'email': 'not-an-email',
            'password': '123',
        }
    
    def test_register_valid_payload_creates_user_and_company(self):
        response = self.client.post(self.register_url, self.valid_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Employee.objects.count(), 1)
        self.assertEqual(Company.objects.count(), 1)
        self.assertTrue(Company.objects.filter(name='Test Company').exists())
        self.assertTrue(Employee.objects.filter(email='john.doe@example.com').exists())
        self.assertEqual(response.data['email'], 'john.doe@example.com')

    def test_register_with_existing_email(self):
        self.client.post(self.register_url, self.valid_payload, format='json')
        response = self.client.post(self.register_url, self.valid_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn('email', response.data)
        self.assertEqual(Employee.objects.count(), 1) # still only one user created

    def test_register_invalid_payload(self):
        response = self.client.post(self.register_url, self.invalid_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Employee.objects.count(), 0)
        self.assertEqual(Company.objects.count(), 0)
        self.assertIn('email', response.data)
        self.assertIn('password', response.data)
        
    def test_register_reuses_existing_company(self):
        Company.objects.create(name='Test Company')
        response = self.client.post(self.register_url, self.valid_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Employee.objects.count(), 1)
        self.assertEqual(Company.objects.count(), 1)  # company should not be duplicated
    
    def test_register_creates_admin_user(self):
        response = self.client.post(self.register_url, self.valid_payload, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        user = Employee.objects.get(email='john.doe@example.com')
        self.assertEqual(user.role, 'admin')


class MeViewTests(APITestCase):
    def setUp(self):
        self.me_url = '/api/auth/me/'
        self.company = Company.objects.create(name='Test Company')
        self.user = Employee.objects.create_user(
            email='test@example.com',
            first_name='Test',
            last_name='User',
            company=self.company,
            role='employee',
            password='StrongPass123',
        )

    def test_me_view_authenticated_user(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.me_url, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], self.user.email)
        self.assertEqual(response.data['first_name'], self.user.first_name)
        self.assertEqual(response.data['last_name'], self.user.last_name)
        self.assertEqual(response.data['role'], self.user.role)
        
class ProfileViewTest(APITestCase):
    def setUp(self):
        self.profile_url = "/api/auth/profile/"
        self.company = Company.objects.create(name="Test Company")
        self.user = Employee.objects.create_user(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            company=self.company,
            role="employee",
            password="testpassword",
        )
        self.new_first_name = "UpdatedFirstName"
        self.new_email = "new_test@example.com"
        self.invalid_email = "invalid-email"

    def test_retrieve_profile_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get(self.profile_url, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], self.user.email)
        self.assertEqual(response.data["first_name"], self.user.first_name)

    def test_retrieve_profile_unauthenticated(self):
        response = self.client.get(self.profile_url, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_profile_authenticated(self):
        self.client.force_authenticate(user=self.user)
        payload = {"first_name": self.new_first_name, "email": self.new_email}
        response = self.client.patch(self.profile_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, self.new_first_name)
        self.assertEqual(self.user.email, self.new_email)
        self.assertEqual(response.data["first_name"], self.new_first_name)
        self.assertEqual(response.data["email"], self.new_email)

    def test_update_profile_unauthenticated(self):
        payload = {"first_name": self.new_first_name}
        response = self.client.put(self.profile_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_update_profile_with_invalid_email(self):
        self.client.force_authenticate(user=self.user)
        payload = {"email": self.invalid_email}
        response = self.client.patch(self.profile_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.user.refresh_from_db()

class ChangePasswordViewTest(APITestCase):
    def setUp(self):
        self.change_password_url = "/api/auth/change-password/"
        self.company = Company.objects.create(name="Test Company")
        self.old_password = "old_strong_password"
        self.new_password = "new_strong_password"
        self.user = Employee.objects.create_user(
            email="test@example.com",
            password=self.old_password,
            company=self.company,
        )

    def test_change_password_authenticated(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "old_password": self.old_password,
            "new_password": self.new_password,
        }
        response = self.client.post(self.change_password_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.new_password))
        self.assertFalse(self.user.check_password(self.old_password))

    def test_change_password_unauthenticated(self):
        payload = {
            "old_password": self.old_password,
            "new_password": self.new_password,
        }
        response = self.client.post(self.change_password_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_change_password_with_incorrect_old_password(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "old_password": "wrong_old_password",
            "new_password": self.new_password,
        }
        response = self.client.post(self.change_password_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("old_password", response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password(self.old_password))

    def test_change_password_new_password_same_as_old(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "old_password": self.old_password,
            "new_password": self.old_password,
        }
        response = self.client.post(self.change_password_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data)

    def test_change_password_new_password_too_short(self):
        self.client.force_authenticate(user=self.user)
        payload = {
            "old_password": self.old_password,
            "new_password": "short",
        }
        response = self.client.post(self.change_password_url, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("new_password", response.data)


class LogoutViewTest(APITestCase):
    def setUp(self):
        self.logout_url = "/api/auth/logout/"
        self.company = Company.objects.create(name="Test Company")
        self.user = Employee.objects.create_user(
            email="test@example.com",
            password="testpassword",
            company=self.company,
        )
        self.refresh = RefreshToken.for_user(self.user)
        self.valid_payload = {"refresh": str(self.refresh)}
        self.invalid_payload = {"refresh": "invalid_token"}

    def test_logout_authenticated_user(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.logout_url, self.valid_payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_205_RESET_CONTENT)
        # check if the token is blacklisted
        self.assertTrue(BlacklistedToken.objects.filter(token__jti=self.refresh.payload['jti']).exists())

    def test_logout_unauthenticated_user(self):
        response = self.client.post(self.logout_url, self.valid_payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_with_invalid_token(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.logout_url, self.invalid_payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("detail", response.data)

    def test_logout_without_refresh_token(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post(self.logout_url, {}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("refresh", response.data)
