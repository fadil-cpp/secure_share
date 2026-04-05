from django.urls import path

from .views import dashboard_view, download_view

app_name = 'files'

urlpatterns = [
    path('', dashboard_view, name='dashboard'),
    path('download/<uuid:file_id>/', download_view, name='download'),
]
