from rest_framework import serializers
from .models import CustomUser, CustomUserManager
from django.contrib.auth import authenticate

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['id', 'name', 'email', 'phone', 'role', 'profile_picture',] 
        read_only_fields = ['id', 'role']

class RegisterUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ['name', 'email', 'phone', 'password', 'role']
        extra_kwargs = {'password': {'write_only': True,  'required': True}}

    def validate_role(self, value):
        request_user = self.context['request'].user
        if request_user.role != 'superadmin':
            raise serializers.ValidationError("Only superadmin can assign roles.")
        if value == 'superadmin':
            raise serializers.ValidationError("Cannot assign superadmin role.")
        return value

    def create(self, validated_data):
        return CustomUser.objects.create_user(**validated_data)

# class LoginSerializer(serializers.Serializer):
#     email = serializers.EmailField()
#     password = serializers.CharField(write_only=True)
  
#     def validate(self, data):
#         user = authenticate(email=data['email'], password=data['password'])
#         if not user:
#             raise serializers.ValidationError("Invalid credentials")
#         data['user'] = user
#         return data


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(style={'input_type': 'password'})

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(email=email, password=password)
            if user:
                attrs['user'] = user
                return attrs
            raise serializers.ValidationError('Invalid email or password.')
        raise serializers.ValidationError('Must include "email" and "password".')