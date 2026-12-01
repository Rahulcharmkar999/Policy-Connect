"""
Homepage view for Policy Connect.

Renders the main portal landing page with localized categories,
hero carousel slides, and latest scheme updates.
"""

from django.db.models import Sum
from django.shortcuts import render

from ..i18n import (
    get_request_language,
    localize_category,
    localize_hero_slides,
    localize_scheme,
)
from ..models import Category, HeroSlide, Scheme, SiteSettings
from .seed_initial_data import seed_hero_slides, seed_initial_data


def index(request):
    """Render the homepage with localized categories, hero carousel slides, and latest updates."""
    seed_initial_data()
    seed_hero_slides()
    SiteSettings.get_solo()
    lang = get_request_language(request)
    raw_categories = Category.objects.all().order_by('id')
    total_schemes = raw_categories.aggregate(total=Sum('total_count'))['total'] or 0
    categories = [localize_category(c, lang) for c in raw_categories]
    latest_updates = [
        localize_scheme(s, lang)
        for s in Scheme.objects.filter(is_new_update=True).select_related('category')
    ]
    hero_slides = localize_hero_slides(HeroSlide.objects.filter(is_active=True), lang)
    return render(request, 'index.html', {
        'categories': categories,
        'total_schemes': total_schemes,
        'latest_updates': latest_updates,
        'hero_slides': hero_slides,
    })
