from django.apps import AppConfig


class SecureShareAuthConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'auth'
    label = 'secure_auth'
    verbose_name = 'SecureShare Authentication'
