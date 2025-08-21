from rest_framework.views import APIView
import os
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from rest_framework import status
from rest_framework.authentication import BasicAuthentication
from datetime import timedelta
from rest_framework.permissions import IsAuthenticated
from rest_framework_simplejwt.tokens import RefreshToken, AccessToken
from rest_framework_simplejwt.settings import api_settings
from rest_framework.parsers import MultiPartParser, FormParser
from django.utils.timezone import now
from .models import CustomUser
from .authentication import CookieJWTAuthentication
from .serializers import (
    UserSerializer,
    RegisterUserSerializer,
    LoginSerializer,
)
from .base import CsrfExemptAPIView

def get_tokens_for_user(user):
    # Custom lifetimes
    access_lifetime = int(os.getenv("ACCESS_TOKEN_LIFETIME", 3600))        # seconds
    refresh_lifetime = int(os.getenv("REFRESH_TOKEN_LIFETIME", 604800))    # seconds

    # Generate refresh token and set its expiration
    refresh = RefreshToken.for_user(user)
    refresh.set_exp(lifetime=timedelta(seconds=refresh_lifetime))

    # Generate access token manually with custom exp
    access = AccessToken.for_user(user)
    access.set_exp(lifetime=timedelta(seconds=access_lifetime))

    return {
        'refresh': str(refresh),
        'access': str(refresh.access_token),
    }
# Register User (Only Superadmin can do this)
class RegisterUserView(CsrfExemptAPIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    def post(self, request):
        serializer = RegisterUserSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            user = serializer.save()
            
            return Response({
                'name': user.name,
                'email': user.email,
                'phone': user.phone,
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
class UserListView(APIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        admins = CustomUser.objects.filter(role="admin")
        serializer = UserSerializer(admins, many=True)
        return Response(serializer.data)
    
class UpdateUserView(CsrfExemptAPIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def put(self, request, user_id):
        try:
            user = CustomUser.objects.get(id=user_id)
            # if user.role == "superadmin":
            #     return Response({"error": "Cannot update superadmin user"}, status=status.HTTP_403_FORBIDDEN)

            serializer = UserSerializer(user, data=request.data, partial=True)
            if serializer.is_valid():
                serializer.save()
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        except CustomUser.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)    
   
   
class UpdateUserViewWithPassword(CsrfExemptAPIView):
    
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]  # ✅ Add this to handle file uploads

    def put(self, request, user_id):
        try:
            user = CustomUser.objects.get(id=user_id)

            # if user.role == "superadmin":
            #     return Response({"error": "Cannot update superadmin user"}, status=status.HTTP_403_FORBIDDEN)

            password = request.data.get("password")
            if password:
                user.set_password(password)

            update_data = request.data.copy()
            update_data.pop("password", None)

            # ✅ Handle profile picture upload
            if "profile_picture" in request.FILES:
                user.profile_picture = request.FILES["profile_picture"]

            serializer = UserSerializer(user, data=update_data, partial=True)
            if serializer.is_valid():
                serializer.save()
                if password:
                    user.save()  # Save again if password was changed
                return Response(serializer.data, status=status.HTTP_200_OK)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        except CustomUser.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

    
class UserDeleteView(CsrfExemptAPIView):
    
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    def delete(self, request, user_id):
        try:
            user = CustomUser.objects.get(id=user_id)
            if user.role == "superadmin":
                return Response({"error": "Cannot delete superadmin user"}, status=status.HTTP_403_FORBIDDEN)

            user.delete()
            return Response({"USER Deleted"},status=status.HTTP_204_NO_CONTENT)
        except CustomUser.DoesNotExist:
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)    

# Login View (Set tokens in HttpOnly cookies and return role)
class LoginView(CsrfExemptAPIView):
     authentication_classes = []  # No authentication needed for login
     permission_classes = [AllowAny] 
     
     def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']

            tokens = get_tokens_for_user(user)

            access_token_lifetime = int(os.getenv("ACCESS_TOKEN_LIFETIME", 3600))
            refresh_token_expiry = now() + api_settings.REFRESH_TOKEN_LIFETIME

            response = Response({
    "email": user.email,
    "name": user.name,
    "role": user.role,
    "id": user.id,
    "profile_pic": user.profile_picture.url if user.profile_picture else None
}, status=status.HTTP_200_OK)

            response.set_cookie(
                    key='access_token',
                    value=tokens['access'],
                    expires=now() + timedelta(seconds=access_token_lifetime),
                    httponly=True,
                    secure=True,               # REQUIRED for HTTPS
                    samesite='None'            # Use 'None' for cross-site requests (e.g., frontend at different domain)
                )
            response.set_cookie(
                    key='refresh_token',
                    value=tokens['refresh'],
                    expires=refresh_token_expiry,
                    httponly=True,
                    secure=True,               # Same here
                    samesite='None'            # Same here
                )


            return response

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Logout View (Clear cookies and optionally blacklist token)
class LogoutView(CsrfExemptAPIView):
    
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        response = Response(status=status.HTTP_205_RESET_CONTENT)

        # Delete cookies
        response.delete_cookie('access_token')
        response.delete_cookie('refresh_token')

        try:
            refresh_token = request.COOKIES.get("refresh_token")
            if refresh_token:
                token = RefreshToken(refresh_token)
                token.blacklist()
        except Exception:
            pass

        return response

# Get current logged-in user
class CurrentUserView(APIView):
    authentication_classes = [CookieJWTAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({
            "id": request.user.id,
            "email": request.user.email,
            "name": request.user.name,
            "role": request.user.role
        })
