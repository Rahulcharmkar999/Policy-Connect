"""
Single Scheme Detail page view for Policy Connect.

Displays full scheme benefits, eligibility, required documents,
step-by-step application instructions, and official portal links.
"""

from django.shortcuts import get_object_or_404, render

from ..i18n import get_request_language, localize_scheme
from ..models import Scheme, SchemeChange
from .seed_initial_data import seed_initial_data


def scheme_detail(request, scheme_id):
    """Display full details (benefits, eligibility, documents, apply steps) for a single scheme."""
    seed_initial_data()
    lang = get_request_language(request)
    raw_scheme = get_object_or_404(Scheme.objects.select_related('category'), pk=scheme_id)
    raw_other_schemes = (
        Scheme.objects.exclude(pk=raw_scheme.id)
        .select_related('category')
        .order_by('-is_new_update', 'title')
    )
    recent_approved_changes = (
        SchemeChange.objects.filter(scheme=raw_scheme, status='approved')
        .select_related('source')
        .order_by('-published_at', '-detected_at')[:5]
    )
    return render(request, 'scheme_detail.html', {
        'scheme': localize_scheme(raw_scheme, lang),
        'raw_scheme': raw_scheme,
        'recent_approved_changes': recent_approved_changes,
        'other_schemes': [localize_scheme(s, lang) for s in raw_other_schemes],
    })
