from django.urls import path
from .views import RegisterUserView, LoginView, LogoutView, CurrentUserView, UserListView, UserDeleteView, UpdateUserView, UpdateUserViewWithPassword

urlpatterns = [
    path('register/', RegisterUserView.as_view(), name='register'),
    path('list/', UserListView.as_view(), name='list_users'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('delete/<int:user_id>/', UserDeleteView.as_view(), name='delete_user'),
    path('update/<int:user_id>/', UpdateUserView.as_view(), name='update_user'),
    path('updatepass/<int:user_id>/', UpdateUserViewWithPassword.as_view(), name='update_user_password'),
    path('me/', CurrentUserView.as_view(), name='me'),
]
