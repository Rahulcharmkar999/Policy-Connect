from .models import SiteSettings, Category, SavedPolicy
from .i18n import (
    SUPPORTED_LANGUAGES,
    get_request_language,
    get_language_meta,
    get_ui_strings,
    localize_site_settings,
    localize_category,
)


# --- Section: Global Template Context Processor ---
def site_settings_context(request):
    """Inject localized site settings, navigation categories, i18n strings, and saved schemes into every template."""
    lang = get_request_language(request)

    # --- Subsection: Site Settings ---
    try:
        settings_obj = SiteSettings.get_solo()
        localized_settings = localize_site_settings(settings_obj, lang)
    except Exception:
        localized_settings = None

    # --- Subsection: Navigation Categories ---
    try:
        nav_categories = [
            localize_category(c, lang) for c in Category.objects.all().order_by('id')
        ]
    except Exception:
        nav_categories = []

    # --- Subsection: Authenticated User's Saved Policies ---
    saved_scheme_ids = set()
    if getattr(request, 'user', None) and request.user.is_authenticated:
        try:
            saved_scheme_ids = set(
                SavedPolicy.objects.filter(user=request.user).values_list('scheme_id', flat=True)
            )
        except Exception:
            saved_scheme_ids = set()

    return {
        'site_settings': localized_settings,
        'current_lang': lang,
        'current_lang_meta': get_language_meta(lang),
        'supported_languages': SUPPORTED_LANGUAGES,
        't': get_ui_strings(lang),
        'nav_categories': nav_categories,
        'saved_scheme_ids': saved_scheme_ids,
    }
