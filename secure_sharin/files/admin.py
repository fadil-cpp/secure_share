from django.contrib import admin

from .models import SecureFile


@admin.register(SecureFile)
class SecureFileAdmin(admin.ModelAdmin):
    list_display = (
        'original_filename',
        'owner',
        'upload_time',
        'expiry_time',
        'download_count',
        'download_limit',
        'is_destroyed',
    )
    list_filter = ('is_destroyed', 'upload_time', 'expiry_time')
    search_fields = ('original_filename', 'owner__username', 'id')
