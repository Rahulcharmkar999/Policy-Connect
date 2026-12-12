"""
Public Scheme Update History & Live Updates Polling API views for Policy Connect.
"""

from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from ..models import PortalNotification, Scheme, SchemeChange, UserNotificationRead


def update_history(request):
    """Render the dedicated Scheme Update History page showing verified, approved updates."""
    scheme_id = request.GET.get('scheme')
    field_filter = request.GET.get('field', '').strip()

    changes_qs = (
        SchemeChange.objects.filter(status='approved')
        .select_related('scheme', 'source', 'reviewed_by')
        .order_by('-published_at', '-detected_at')
    )
    if scheme_id and scheme_id.isdigit():
        changes_qs = changes_qs.filter(scheme_id=int(scheme_id))
    if field_filter:
        changes_qs = changes_qs.filter(field_name=field_filter)

    schemes_list = Scheme.objects.order_by('title').only('id', 'title')
    return render(request, 'update_history.html', {
        'changes': changes_qs[:100],
        'schemes_list': schemes_list,
        'selected_scheme_id': int(scheme_id) if (scheme_id and scheme_id.isdigit()) else None,
        'selected_field': field_filter,
        'field_choices': list(SchemeChange.FIELD_LABELS.items()),
    })


def api_updates_poll(request):
    """
    Lightweight polling endpoint for live User Dashboard notifications and approved scheme updates.
    Returns unread count, recent notifications, and approved changes since `since` timestamp.
    """
    since_param = request.GET.get('since', '').strip()
    since_dt = parse_datetime(since_param) if since_param else None

    notifs_qs = PortalNotification.objects.filter(is_active=True).select_related('scheme')
    if since_dt is not None:
        new_notifs_qs = notifs_qs.filter(created_at__gt=since_dt)
    else:
        new_notifs_qs = notifs_qs[:5]

    unread_count = 0
    if request.user.is_authenticated:
        read_ids = set(
            UserNotificationRead.objects.filter(user=request.user).values_list('notification_id', flat=True)
        )
        unread_count = notifs_qs.exclude(id__in=read_ids).count()

    changes_qs = SchemeChange.objects.filter(status='approved').select_related('scheme').order_by('-published_at')
    if since_dt is not None:
        changes_qs = changes_qs.filter(published_at__gt=since_dt)
    else:
        changes_qs = changes_qs[:5]

    return JsonResponse({
        'ok': True,
        'server_time': timezone.now().isoformat(),
        'unread_count': unread_count,
        'new_notifications': [
            {
                'id': n.id,
                'title': n.title,
                'message': n.message[:200],
                'notif_type': n.notif_type,
                'scheme_id': n.scheme_id,
                'created_at': n.created_at.isoformat(),
            }
            for n in new_notifs_qs[:10]
        ],
        'recent_changes': [
            {
                'id': c.id,
                'scheme_id': c.scheme_id,
                'scheme_title': c.scheme.title,
                'field_label': c.field_label,
                'new_value': c.new_value[:160],
                'published_at': c.published_at.isoformat() if c.published_at else None,
            }
            for c in changes_qs[:10]
        ],
    })
