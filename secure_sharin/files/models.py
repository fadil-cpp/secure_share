import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class SecureFile(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='secure_files',
    )
    original_filename = models.CharField(max_length=255)
    encrypted_filename = models.CharField(max_length=255, unique=True)
    upload_time = models.DateTimeField(auto_now_add=True)
    expiry_time = models.DateTimeField(null=True, blank=True)
    download_limit = models.PositiveIntegerField(default=1)
    download_count = models.PositiveIntegerField(default=0)
    password_hash = models.CharField(max_length=255, blank=True)
    is_destroyed = models.BooleanField(default=False)
    size_bytes = models.PositiveBigIntegerField(default=0)

    class Meta:
        ordering = ['-upload_time']

    def __str__(self):
        return f'{self.original_filename} ({self.owner})'

    @property
    def has_password(self):
        return bool(self.password_hash)

    @property
    def is_expired(self):
        return bool(self.expiry_time and timezone.now() > self.expiry_time)

    @property
    def limit_reached(self):
        return self.download_count >= self.download_limit

    @property
    def is_available(self):
        return not self.is_destroyed and not self.is_expired and not self.limit_reached

    @property
    def status(self):
        if self.is_destroyed or self.limit_reached:
            return 'No longer available'
        if self.is_expired:
            return 'Expired'
        return 'Active'
