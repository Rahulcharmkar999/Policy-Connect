"""
Citizen Authentication Views (Sign In, Sign Up, Sign Out) for Policy Connect.

Supports login via username, email, or phone number, plus citizen account registration.
"""

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.shortcuts import redirect, render

from ..models import Scheme, UserProfile


def ensure_profile(user):
    """Fetch or create a UserProfile for the given user."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


def user_login(request):
    """Handle both Sign In (by username, phone, or email) and Sign Up on the auth page."""
    if request.user.is_authenticated:
        return redirect('user_dashboard')

    next_url = request.GET.get('next') or request.POST.get('next') or ''
    active_mode = request.GET.get('mode', 'signin')

    if request.method == 'POST':
        form_mode = request.POST.get('form_mode', 'signin')

        if form_mode == 'signup':
            active_mode = 'signup'
            username = request.POST.get('username', '').strip()
            email = request.POST.get('email', '').strip()
            phone = request.POST.get('phone', '').strip()
            first_name = request.POST.get('first_name', '').strip()
            last_name = request.POST.get('last_name', '').strip()
            password = request.POST.get('password', '')
            confirm_password = request.POST.get('confirm_password', '')
            citizen_group = request.POST.get('citizen_group', 'All')
            state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'

            if not username or not password:
                messages.error(request, 'Username and password are required.')
            elif password != confirm_password:
                messages.error(request, 'Passwords do not match.')
            elif User.objects.filter(username=username).exists():
                messages.error(request, 'That username is already taken.')
            else:
                user = User.objects.create_user(
                    username=username,
                    email=email,
                    password=password,
                    first_name=first_name,
                    last_name=last_name,
                )
                UserProfile.objects.create(
                    user=user,
                    phone=phone,
                    citizen_group=citizen_group,
                    state=state,
                )
                messages.success(request, 'Account created successfully! Please Sign In to open your User Dashboard.')
                return redirect('user_login')
        else:
            identifier = (
                request.POST.get('identifier')
                or request.POST.get('username')
                or ''
            ).strip()
            password = request.POST.get('password', '')

            resolved_username = identifier
            if identifier and not User.objects.filter(username=identifier).exists():
                profile_match = UserProfile.objects.select_related('user').filter(phone=identifier).first()
                if profile_match:
                    resolved_username = profile_match.user.username
                else:
                    email_match = User.objects.filter(email__iexact=identifier).first()
                    if email_match:
                        resolved_username = email_match.username

            user = authenticate(request, username=resolved_username, password=password)
            if user is not None:
                login(request, user)
                ensure_profile(user)
                if next_url:
                    return redirect(next_url)
                if user.is_staff:
                    return redirect('admin_dashboard')
                return redirect('user_dashboard')
            messages.error(request, 'Invalid credentials. Please check your Mobile / Username / Email and PIN/Password.')

    return render(request, 'auth/login.html', {
        'next_url': next_url,
        'active_mode': active_mode,
        'group_choices': Scheme.GROUP_CHOICES,
    })


def user_register(request):
    """Register a new citizen account and create its associated UserProfile."""
    if request.user.is_authenticated:
        return redirect('user_dashboard')

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        first_name = request.POST.get('first_name', '').strip()
        last_name = request.POST.get('last_name', '').strip()
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')
        citizen_group = request.POST.get('citizen_group', 'All')
        state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'

        if not username or not password:
            messages.error(request, 'Username and password are required.')
        elif password != confirm_password:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'That username is already taken.')
        else:
            user = User.objects.create_user(
                username=username,
                email=email,
                password=password,
                first_name=first_name,
                last_name=last_name,
            )
            UserProfile.objects.create(
                user=user,
                phone=phone,
                citizen_group=citizen_group,
                state=state,
            )
            messages.success(request, 'Account created successfully! Please Sign In to open your User Dashboard.')
            return redirect('user_login')

    return render(request, 'auth/register.html', {
        'group_choices': Scheme.GROUP_CHOICES,
    })


def user_logout(request):
    """Sign out the current user and redirect to the homepage."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('index')
