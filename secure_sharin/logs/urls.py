from django.urls import path

from .views import logs_dashboard_view

app_name = 'logs'

urlpatterns = [
    path('', logs_dashboard_view, name='dashboard'),
]
