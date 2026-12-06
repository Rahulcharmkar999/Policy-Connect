"""
Public JSON APIs for scheme search/filtering, email subscription, and UI language switching.
"""

import json
from django.db.models import Q
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from ..i18n import (
    DEFAULT_LANGUAGE,
    SUPPORTED_CODES,
    get_request_language,
    get_subscribe_strings,
    localize_category,
    localize_scheme,
)
from ..models import Category, Scheme, Subscriber
from .seed_initial_data import seed_initial_data


@csrf_exempt
def api_set_language(request):
    """Persist the user's selected UI language in session and a long-lived cookie."""
    lang = DEFAULT_LANGUAGE
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            lang = (data.get('lang') or DEFAULT_LANGUAGE).strip()
        except Exception:
            lang = DEFAULT_LANGUAGE
    else:
        lang = (request.GET.get('lang') or DEFAULT_LANGUAGE).strip()

    if lang not in SUPPORTED_CODES:
        lang = DEFAULT_LANGUAGE

    request.session['pc_lang'] = lang
    request.session.modified = True
    resp = JsonResponse({'status': 'ok', 'lang': lang})
    resp.set_cookie('pc_lang', lang, max_age=365 * 24 * 60 * 60, path='/', samesite='Lax')
    return resp


def api_schemes(request):
    """Return localized schemes filtered by category, search query, citizen group, level, income, and update status."""
    seed_initial_data()
    lang = get_request_language(request)
    category_slug = request.GET.get('category', '').strip()
    query = request.GET.get('q', '').strip()
    target_group = request.GET.get('group', '').strip()
    level = request.GET.get('level', '').strip()
    max_income = request.GET.get('income', '').strip()
    only_updates = request.GET.get('updates', '').strip()

    qs = Scheme.objects.select_related('category').all().order_by('-is_new_update', '-updated_at')

    category_info = None
    if category_slug and category_slug != 'all':
        try:
            cat = Category.objects.get(slug=category_slug)
            loc_cat = localize_category(cat, lang)
            category_info = {
                'name': loc_cat.name,
                'slug': cat.slug,
                'total_count': cat.total_count,
            }
            qs = qs.filter(category=cat)
        except Category.DoesNotExist:
            qs = qs.none()

    if target_group and target_group != 'All':
        qs = qs.filter(Q(target_group=target_group) | Q(target_group='All'))

    if level and level != 'All':
        qs = qs.filter(level__icontains=level)

    if max_income and max_income.isdigit():
        qs = qs.filter(max_income__gte=int(max_income))

    if only_updates == '1':
        qs = qs.filter(is_new_update=True)

    results = []
    q_lower = query.lower()
    for s in qs:
        loc_s = localize_scheme(s, lang)
        if q_lower:
            haystack = ' '.join([
                s.title, s.ministry, s.benefits, s.eligibility,
                loc_s.title, loc_s.ministry, loc_s.benefits, loc_s.eligibility,
            ]).lower()
            if q_lower not in haystack:
                continue
        results.append({
            'id': s.id,
            'title': loc_s.title,
            'category': loc_s.category.name,
            'ministry': loc_s.ministry,
            'level': loc_s.level_display,
            'is_central': 'Central' in s.level,
            'target_group': loc_s.target_group_display,
            'max_income': s.max_income,
            'benefits': loc_s.benefits,
            'eligibility': loc_s.eligibility,
            'documents': loc_s.documents,
            'apply_procedure': loc_s.apply_procedure,
            'official_url': s.official_url,
            'is_new_update': s.is_new_update,
            'update_note': loc_s.update_note,
            'updated_at': s.updated_at.strftime('%d %b %Y'),
        })

    return JsonResponse({
        'category_info': category_info,
        'count': len(results),
        'schemes': results,
    })


@csrf_exempt
def api_subscribe(request):
    """Subscribe a citizen's email address to scheme update alerts."""
    lang = get_request_language(request)
    sub_str = get_subscribe_strings(lang)
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            email = data.get('email', '').strip()
            pref = data.get('category', 'All').strip()
            if not email or '@' not in email:
                return JsonResponse({'status': 'error', 'message': sub_str['invalid_email']}, status=400)
            Subscriber.objects.get_or_create(email=email, defaults={'preferred_category': pref})
            return JsonResponse({'status': 'ok', 'message': sub_str['success'].format(email=email)})
        except Exception as e:
            return JsonResponse({'status': 'error', 'message': str(e)}, status=400)
    return JsonResponse({'status': 'error', 'message': 'Invalid method'}, status=405)


from django.http import JsonResponse
from ..i18n import get_request_language, localize_scheme
from ..models import Scheme


def api_live_updates(request):
    lang = get_request_language(request)
    raw_updates = Scheme.objects.filter(
        is_published=True,
        is_new_update=True
    ).select_related('category').order_by('-updated_at', '-id')[:10]

    data = []
    for s in raw_updates:
        u = localize_scheme(s, lang)
        is_dict = isinstance(u, dict)
        level = u['level'] if is_dict else u.level
        data.append({
            'id': u['id'] if is_dict else u.id,
            'title': u['title'] if is_dict else u.title,
            'level': level,
            'level_display': s.get_level_display(),
            'update_note': (u.get('update_note') if is_dict else u.update_note) or 'New update available',
            'official_url': u['official_url'] if is_dict else u.official_url,
        })

    return JsonResponse({'updates': data, 'count': len(data)})
