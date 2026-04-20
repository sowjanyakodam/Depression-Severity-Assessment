from django.urls import path
from . import views
from django.contrib.auth import views as auth_views
from .views import register_view
from django.contrib.auth.views import LogoutView
from .views import CustomLogoutView

urlpatterns = [
    path('', views.home_view, name='home'),
    path('home/', views.home_view, name='home'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('about/',views.about_view,name='about'),
    path('register/', register_view, name='register'),
    path('profile/', views.profile_view, name='profile'),
    path('history/', views.history_view, name='history'),
    path('test/', views.test_view, name='test'),
    path('contact/', views.contact_view, name='contact'),
    path('predict/', views.predict_view, name='predict'),
    path('feedback/', views.feedback_view, name='feedback'),
    path('change-password/', auth_views.PasswordChangeView.as_view(template_name='change_password.html'), name='change_password')
    
]