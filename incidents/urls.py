from django.urls import path
from django.contrib.auth import views as auth_views
from . import views

urlpatterns = [
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('verify-otp/', views.verify_otp, name='verify_otp'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('create/', views.create_incident, name='create_incident'),
    path('incident/<int:id>/', views.incident_detail, name='incident_detail'),
    path('incident/<int:id>/edit/', views.edit_incident, name='edit_incident'),
    path('incident/<int:id>/status/', views.update_incident_status, name='update_incident_status'),
    path('incident/<int:id>/assign/', views.assign_incident, name='assign_incident'),
]