from datetime import timedelta

from django.conf import settings
from django.utils import timezone

from .models import FileAccessLog

INTRUSION_REASONS = {'wrong_password'}


def get_client_ip(request):
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or '0.0.0.0'


def log_access_attempt(secure_file, ip_address, success, reason):
    return FileAccessLog.objects.create(
        secure_file=secure_file,
        ip_address=ip_address,
        success=success,
        reason=reason,
    )


def get_active_cooldown_until(secure_file, ip_address):
    now = timezone.now()
    window_start = now - timedelta(minutes=settings.SECURE_FILE_FAILURE_WINDOW_MINUTES)
    failed_attempts = FileAccessLog.objects.filter(
        secure_file=secure_file,
        ip_address=ip_address,
        success=False,
        reason__in=INTRUSION_REASONS,
        timestamp__gte=window_start,
    ).order_by('-timestamp')

    if failed_attempts.count() < settings.SECURE_FILE_FAILURE_THRESHOLD:
        return None

    latest_failure = failed_attempts.first()
    blocked_until = latest_failure.timestamp + timedelta(
        minutes=settings.SECURE_FILE_COOLDOWN_MINUTES
    )
    if blocked_until > now:
        return blocked_until
    return None
