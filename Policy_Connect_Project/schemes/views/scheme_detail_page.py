"""
Single Scheme Detail page view for Policy Connect.

Displays full scheme benefits, eligibility, required documents,
step-by-step application instructions, and official portal links.
"""

from django.shortcuts import get_object_or_404, render

from ..i18n import get_request_language, localize_scheme
from ..models import Scheme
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
    return render(request, 'scheme_detail.html', {
        'scheme': localize_scheme(raw_scheme, lang),
        'other_schemes': [localize_scheme(s, lang) for s in raw_other_schemes],
    })
