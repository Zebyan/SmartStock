from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Company, Employee

Employee = get_user_model()

class CompanySerializer(serializers.ModelSerializer):
    class Meta:
        model = Company
        fields = ['id', 'name', 'subscription_plan', 'created_at']


class EmployeeSerializer(serializers.ModelSerializer):
    company = serializers.SerializerMethodField()

    class Meta:
        model = Employee
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'company']

    def get_company(self, obj):
        company = getattr(obj, 'company', None)
        if not company:
            return None
        return getattr(company, 'name', None)


class RegisterCompanySerializer(serializers.ModelSerializer):
    """
    Docstring for RegisterCompany
        - First user of a company has admin rights
        - If company doesn't exist, create it 
    """

    password = serializers.CharField(write_only=True, min_length=8)
    company_name = serializers.CharField(write_only=True)

    class Meta:
        model = Employee
        fields = [
            'company_name',
            'first_name',
            'last_name',
            'email',
            'password'
        ]
    
    def create(self, validated_data):
        company_name = validated_data.pop('company_name')
        password = validated_data.pop('password')
        company, _ = Company.objects.get_or_create(name=company_name)

        user = Employee(
            company=company,
            role = 'admin',
            **validated_data
        )
        user.set_password(password)
        user.save()
        return user


class UpdateProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Employee
        fields = ['first_name', 'last_name', 'email']    


class ChangePasswordSerializer(serializers.Serializer):
    old_password = serializers.CharField(required=True, write_only=True)
    new_password = serializers.CharField(required=True, write_only=True, min_length=8)

    def validate_old_password(self, value):
        user = self.context['request'].user
        if not user.check_password(value):
            raise serializers.ValidationError('Old password is incorrect.')
        return value
    
    def validate(self, attrs):
        if attrs['old_password'] == attrs['new_password']:
            raise serializers.ValidationError({'new_password': 'New password must be different from the old password.'})
        return attrs
    
    def save(self, **kwargs):
        user = self.context['request'].user
        new_password = self.validated_data['new_password']
        user.set_password(new_password)
        user.save()
        return user
    

class LogoutSerializer(serializers.Serializer):
    """
        Serializer for logging out a user.
        - expects a refresh token; blacklist it.
    """
    refresh = serializers.CharField()

    def validate(self, attrs):
        if not attrs.get('refresh'):
            raise serializers.ValidationError('Refresh token is required for logout.')
        return attrs

    
