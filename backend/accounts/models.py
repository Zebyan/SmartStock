from django.db import models
from django.contrib.auth.models import AbstractUser, BaseUserManager

from .managers import EmployeeManager

class Company(models.Model):
    name = models.CharField(max_length=255)
    subscription_plan = models.CharField(
        max_length=50,
        choices=[
            ('free', 'Free'),
            ('premium', 'Premium'),
            ('enterprise', 'Enterprise'),
        ],
        default='free'
    )
    created_at = models.DateTimeField(auto_now_add=True) 
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        verbose_name = "Company"
        verbose_name_plural = "Companies"
        ordering = ['name']

        constraints = [models.UniqueConstraint(
            fields=['name'],
            name='unique_company_name',
            )
        ]
        
        permissions  = []

    def __str__(self):
            return self.name


class Employee(AbstractUser):
    username=None # log in with email, not username
    email = models.EmailField(unique=True)

    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)

    company = models.ForeignKey(
        Company,
        on_delete=models.CASCADE,
        related_name='employees',
        null=True,
        blank=True
    )

    ROLES_CHOICES = [
        ('admin', 'Admin'),
        ('manager', 'Manager'),
        ('staff', 'Sraff')
    ]

    role = models.CharField(
        max_length=20,
        choices = ROLES_CHOICES,
        default='staff'
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['first_name', 'last_name']

    objects = EmployeeManager()

    class Meta:
        verbose_name = 'Employee'
        verbose_name_plural = 'Employees'
        ordering = ['first_name', 'last_name']


    def __str__ (self):
        if self.company:
            return f"{self.email} ({self.company.name})"
        return self.email
    



