"""
Citizen User Dashboard & Bookmark Toggle API views for Policy Connect.

Handles personal profile updates, saved/bookmarked policies,
notification read status, and personalized scheme recommendations.
"""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from ..models import PortalNotification, SavedPolicy, Scheme, SchemeChange, UserNotificationRead
from .auth_pages import ensure_profile
from .seed_initial_data import seed_notifications_if_empty


@login_required(login_url='user_login')
def user_dashboard(request):
    """Render and handle POST actions for the citizen's personal dashboard."""
    profile = ensure_profile(request.user)
    seed_notifications_if_empty()

    active_tab = request.GET.get('tab', 'overview')
    if active_tab not in ('overview', 'profile', 'saved', 'notifications', 'guide'):
        active_tab = 'overview'

    if request.method == 'POST':
        action = request.POST.get('action', '')
        if action == 'update_profile':
            request.user.first_name = request.POST.get('first_name', '').strip()
            request.user.last_name = request.POST.get('last_name', '').strip()
            request.user.email = request.POST.get('email', '').strip()
            request.user.save()

            profile.phone = request.POST.get('phone', '').strip()
            profile.state = request.POST.get('state', 'Madhya Pradesh').strip() or 'Madhya Pradesh'
            profile.district = request.POST.get('district', '').strip()
            profile.citizen_group = request.POST.get('citizen_group', 'All')
            try:
                profile.annual_income = int(request.POST.get('annual_income') or 300000)
            except ValueError:
                profile.annual_income = 300000
            profile.save()
            messages.success(request, 'Your profile has been updated successfully.')
            return redirect('/user-dashboard/?tab=profile')

        elif action == 'remove_saved':
            saved_id = request.POST.get('saved_id')
            SavedPolicy.objects.filter(id=saved_id, user=request.user).delete()
            messages.info(request, 'Scheme removed from your saved policies.')
            return redirect('/user-dashboard/?tab=saved')

        elif action == 'update_note':
            saved_id = request.POST.get('saved_id')
            note = request.POST.get('notes', '').strip()[:255]
            SavedPolicy.objects.filter(id=saved_id, user=request.user).update(notes=note)
            messages.success(request, 'Note updated.')
            return redirect('/user-dashboard/?tab=saved')

        elif action == 'mark_all_read':
            active_notifs = PortalNotification.objects.filter(is_active=True)
            for n in active_notifs:
                UserNotificationRead.objects.get_or_create(user=request.user, notification=n)
            messages.success(request, 'All notifications marked as read.')
            return redirect('/user-dashboard/?tab=notifications')

        elif action == 'mark_single_read':
            notif_id = request.POST.get('notif_id')
            notif = PortalNotification.objects.filter(id=notif_id).first()
            if notif:
                UserNotificationRead.objects.get_or_create(user=request.user, notification=notif)
            return redirect('/user-dashboard/?tab=notifications')

    saved_policies = SavedPolicy.objects.filter(user=request.user).select_related('scheme', 'scheme__category')
    notifications = PortalNotification.objects.filter(is_active=True).select_related('scheme')
    read_ids = set(
        UserNotificationRead.objects.filter(user=request.user).values_list('notification_id', flat=True)
    )
    unread_count = sum(1 for n in notifications if n.id not in read_ids)

    recommended_schemes = Scheme.objects.select_related('category').filter(
        max_income__gte=profile.annual_income
    )
    if profile.citizen_group != 'All':
        recommended_schemes = recommended_schemes.filter(
            Q(target_group=profile.citizen_group) | Q(target_group='All')
        )
    recommended_schemes = recommended_schemes[:6]

    latest_update_scheme = (
        Scheme.objects.filter(is_new_update=True).order_by('-recently_updated_at', '-updated_at', '-id').first()
        or Scheme.objects.order_by('-id').first()
    )
    recent_approved_changes = (
        SchemeChange.objects.filter(status='approved')
        .select_related('scheme')
        .order_by('-published_at', '-detected_at')[:5]
    )

    return render(request, 'dashboards/user_dashboard.html', {
        'active_tab': active_tab,
        'profile': profile,
        'group_choices': Scheme.GROUP_CHOICES,
        'saved_policies': saved_policies,
        'saved_count': saved_policies.count(),
        'notifications': notifications,
        'read_ids': read_ids,
        'unread_count': unread_count,
        'recommended_schemes': recommended_schemes,
        'latest_update_scheme': latest_update_scheme,
        'recent_approved_changes': recent_approved_changes,
    })


@require_POST
def api_toggle_save(request, scheme_id):
    """AJAX endpoint to bookmark or unbookmark a scheme for the authenticated user."""
    if not request.user.is_authenticated:
        return JsonResponse({
            'ok': False,
            'login_required': True,
            'login_url': f'/login/?next=/scheme/{scheme_id}/',
            'message': 'Please sign in to bookmark schemes.',
        }, status=401)

    scheme = get_object_or_404(Scheme, id=scheme_id)
    existing = SavedPolicy.objects.filter(user=request.user, scheme=scheme).first()
    if existing:
        existing.delete()
        saved = False
    else:
        SavedPolicy.objects.create(user=request.user, scheme=scheme)
        saved = True

    count = SavedPolicy.objects.filter(user=request.user).count()
    return JsonResponse({
        'ok': True,
        'saved': saved,
        'saved_count': count,
    })
