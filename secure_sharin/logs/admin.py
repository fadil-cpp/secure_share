from django.contrib import admin

from .models import FileAccessLog


@admin.register(FileAccessLog)
class FileAccessLogAdmin(admin.ModelAdmin):
    list_display = ('secure_file', 'timestamp', 'ip_address', 'success', 'reason')
    list_filter = ('success', 'reason', 'timestamp')
    search_fields = ('secure_file__original_filename', 'secure_file__id', 'ip_address')
