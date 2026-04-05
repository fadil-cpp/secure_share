from django.shortcuts import redirect


def index(request):
    if request.user.is_authenticated:
        return redirect('files:dashboard')
    return redirect('auth:login')
