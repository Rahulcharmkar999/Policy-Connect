from django import template
from django.contrib.auth.models import User
from django.db.models import Count, Sum
from schemes.models import Category, Scheme, Subscriber, HeroSlide, SavedPolicy

register = template.Library()


# --- Section: Admin Dashboard Portal Statistics Tag ---
@register.simple_tag
def get_portal_db_stats():
    """Return aggregate counts and recent records for the Django admin index dashboard."""
    # --- Subsection: Scheme & Category Counts ---
    total_schemes_db = Scheme.objects.count()
    central_count = Scheme.objects.filter(level='Central').count()
    state_count = Scheme.objects.exclude(level='Central').count()
    categories_count = Category.objects.count()
    indexed_total = Category.objects.aggregate(total=Sum('total_count'))['total'] or 0
    updates_count = Scheme.objects.filter(is_new_update=True).count()
    subscribers_count = Subscriber.objects.count()
    slides_count = HeroSlide.objects.filter(is_active=True).count()
    recent_schemes = Scheme.objects.select_related('category').order_by('-updated_at', '-id')[:8]

    # --- Subsection: User & Saved Policy Counts ---
    users_count = User.objects.count()
    saved_policies_count = SavedPolicy.objects.count()
    recent_users = (
        User.objects.select_related('profile')
        .annotate(saved_count=Count('saved_policies'))
        .order_by('-date_joined')[:15]
    )

    return {
        'total_schemes_db': total_schemes_db,
        'central_count': central_count,
        'state_count': state_count,
        'categories_count': categories_count,
        'indexed_total': indexed_total,
        'updates_count': updates_count,
        'subscribers_count': subscribers_count,
        'slides_count': slides_count,
        'recent_schemes': recent_schemes,
        'users_count': users_count,
        'saved_policies_count': saved_policies_count,
        'recent_users': recent_users,
    }
