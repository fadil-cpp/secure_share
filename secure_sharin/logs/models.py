from django.db import models


class FileAccessLog(models.Model):
    secure_file = models.ForeignKey(
        'files.SecureFile',
        on_delete=models.CASCADE,
        related_name='access_logs',
    )
    timestamp = models.DateTimeField(auto_now_add=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    success = models.BooleanField(default=False)
    reason = models.CharField(max_length=64)

    class Meta:
        ordering = ['-timestamp']

    def __str__(self):
        outcome = 'success' if self.success else 'failure'
        return f'{self.secure_file_id} - {outcome} - {self.reason}'

    @property
    def suspicious(self):
        return not self.success
