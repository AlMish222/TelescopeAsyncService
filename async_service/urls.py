from django.contrib import admin
from django.urls import path
from calculator.views.calculation_view import calculate_accuracy, health_check

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/calculate/', calculate_accuracy, name='calculate-accuracy'),
    path('api/health/', health_check, name='health-check'),
    path('', health_check, name='home'),
]