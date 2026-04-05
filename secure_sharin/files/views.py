from datetime import timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.hashers import check_password, make_password
from django.db import transaction
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from logs.services import get_active_cooldown_until, get_client_ip, log_access_attempt

from .forms import DownloadPasswordForm, UploadFileForm
from .models import SecureFile
from .services import (
    decrypt_file_contents,
    delete_encrypted_file,
    encrypt_and_store_uploaded_file,
    encrypted_file_exists,
)


@login_required
def dashboard_view(request):
    form = UploadFileForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        uploaded_file = form.cleaned_data['file']
        password = form.cleaned_data.get('access_password') or ''
        expiry_hours = form.cleaned_data.get('expiry_hours')
        expiry_time = None
        if expiry_hours:
            expiry_time = timezone.now() + timedelta(hours=expiry_hours)

        encrypted_filename = encrypt_and_store_uploaded_file(uploaded_file)
        SecureFile.objects.create(
            owner=request.user,
            original_filename=uploaded_file.name,
            encrypted_filename=encrypted_filename,
            expiry_time=expiry_time,
            download_limit=form.cleaned_data['download_limit'],
            password_hash=make_password(password) if password else '',
            size_bytes=uploaded_file.size,
        )
        messages.success(request, 'File uploaded and encrypted successfully.')
        return redirect('files:dashboard')

    secure_files = list(
        SecureFile.objects.filter(owner=request.user).prefetch_related('access_logs')
    )
    protected_links = 0
    for secure_file in secure_files:
        secure_file.share_url = request.build_absolute_uri(
            reverse('files:download', args=[secure_file.id])
        )
        if secure_file.has_password:
            protected_links += 1

    context = {
        'form': form,
        'secure_files': secure_files,
        'protected_links': protected_links,
    }
    return render(request, 'files/dashboard.html', context)


def _render_unavailable(request, secure_file, reason, headline, description):
    status_code = 410 if reason in {'expired', 'limit_reached', 'destroyed', 'decryption_error'} else 429
    log_access_attempt(
        secure_file=secure_file,
        ip_address=get_client_ip(request),
        success=False,
        reason=reason,
    )
    return render(
        request,
        'files/download.html',
        {
            'secure_file': secure_file,
            'headline': headline,
            'description': description,
            'is_unavailable': True,
        },
        status=status_code,
    )


def _serve_download(request, secure_file):
    try:
        with transaction.atomic():
            locked_file = SecureFile.objects.select_for_update().get(pk=secure_file.pk)

            if locked_file.is_destroyed or locked_file.limit_reached:
                return _render_unavailable(
                    request,
                    locked_file,
                    'limit_reached',
                    'This file is no longer available',
                    'Its download limit has already been reached.',
                )

            if locked_file.is_expired:
                return _render_unavailable(
                    request,
                    locked_file,
                    'expired',
                    'File expired',
                    'The owner configured this file to expire before this request.',
                )

            if not encrypted_file_exists(locked_file.encrypted_filename):
                return _render_unavailable(
                    request,
                    locked_file,
                    'destroyed',
                    'This file is no longer available',
                    'The encrypted payload is no longer stored on the server.',
                )

            file_bytes = decrypt_file_contents(locked_file.encrypted_filename)
            locked_file.download_count += 1

            if locked_file.download_count >= locked_file.download_limit:
                delete_encrypted_file(locked_file.encrypted_filename)
                locked_file.is_destroyed = True

            locked_file.save(update_fields=['download_count', 'is_destroyed'])

        log_access_attempt(
            secure_file=secure_file,
            ip_address=get_client_ip(request),
            success=True,
            reason='success',
        )
    except ValueError:
        return _render_unavailable(
            request,
            secure_file,
            'decryption_error',
            'This file is no longer available',
            'SecureShare could not decrypt the stored file safely.',
        )

    response = HttpResponse(file_bytes, content_type='application/octet-stream')
    response['Content-Disposition'] = f'attachment; filename="{secure_file.original_filename}"'
    return response


def download_view(request, file_id):
    secure_file = get_object_or_404(SecureFile, pk=file_id)

    if secure_file.is_destroyed or secure_file.limit_reached:
        return _render_unavailable(
            request,
            secure_file,
            'limit_reached',
            'This file is no longer available',
            'Its download limit has already been reached.',
        )

    if secure_file.is_expired:
        return _render_unavailable(
            request,
            secure_file,
            'expired',
            'File expired',
            'The configured expiry time has passed.',
        )

    if not encrypted_file_exists(secure_file.encrypted_filename):
        return _render_unavailable(
            request,
            secure_file,
            'destroyed',
            'This file is no longer available',
            'The encrypted payload is not present on the server anymore.',
        )

    blocked_until = get_active_cooldown_until(secure_file, get_client_ip(request))
    if blocked_until:
        return _render_unavailable(
            request,
            secure_file,
            'cooldown_active',
            'Too many failed attempts. Try later.',
            f'Access for this link is temporarily blocked until {blocked_until:%Y-%m-%d %H:%M}.',
        )

    if not secure_file.has_password:
        if request.method not in {'GET', 'POST'}:
            raise Http404
        return _serve_download(request, secure_file)

    form = DownloadPasswordForm(request.POST or None)
    password_error = None

    if request.method == 'POST' and form.is_valid():
        password = form.cleaned_data['password']
        if check_password(password, secure_file.password_hash):
            return _serve_download(request, secure_file)

        log_access_attempt(
            secure_file=secure_file,
            ip_address=get_client_ip(request),
            success=False,
            reason='wrong_password',
        )
        password_error = 'The password you entered is not correct.'

    context = {
        'secure_file': secure_file,
        'form': form,
        'headline': 'Protected download',
        'description': 'Enter the file password to unlock and decrypt this download.',
        'password_error': password_error,
    }
    return render(request, 'files/download.html', context)
