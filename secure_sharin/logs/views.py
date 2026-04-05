from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q
from django.shortcuts import render

from files.models import SecureFile

from .models import FileAccessLog


@login_required
def logs_dashboard_view(request):
    file_summaries = list(
        SecureFile.objects.filter(owner=request.user).annotate(
            total_attempts=Count('access_logs'),
            failed_attempts=Count('access_logs', filter=Q(access_logs__success=False)),
            successful_attempts=Count('access_logs', filter=Q(access_logs__success=True)),
        )
    )
    recent_logs = FileAccessLog.objects.filter(
        secure_file__owner=request.user
    ).select_related('secure_file')[:100]

    context = {
        'file_summaries': file_summaries,
        'recent_logs': recent_logs,
        'suspicious_count': sum(item.failed_attempts for item in file_summaries),
    }
    return render(request, 'logs/dashboard.html', context)
