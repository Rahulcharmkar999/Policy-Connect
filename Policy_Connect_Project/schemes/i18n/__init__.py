"""
Internationalization (i18n) helpers for Policy Connect.
Default language is English ('en').
"""
from .ui_translations import (
    SUPPORTED_LANGUAGES,
    DEFAULT_LANGUAGE,
    UI_TRANSLATIONS,
    CATEGORY_TRANSLATIONS,
    LEVEL_TRANSLATIONS,
    GROUP_TRANSLATIONS,
    SITE_SETTINGS_TRANSLATIONS,
    HERO_SLIDE_TRANSLATIONS,
)
from .scheme_translations import (
    SCHEME_TRANSLATIONS,
    CHATBOT_STRINGS,
    SUBSCRIBE_STRINGS,
)

SUPPORTED_CODES = {item['code'] for item in SUPPORTED_LANGUAGES}


def get_request_language(request):
    """Return active language code from session or cookie, defaulting to 'en'."""
    lang = None
    if hasattr(request, 'session'):
        lang = request.session.get('pc_lang')
    if not lang and hasattr(request, 'COOKIES'):
        lang = request.COOKIES.get('pc_lang')
    if lang in SUPPORTED_CODES:
        return lang
    return DEFAULT_LANGUAGE


def get_language_meta(lang):
    for item in SUPPORTED_LANGUAGES:
        if item['code'] == lang:
            return item
    return SUPPORTED_LANGUAGES[0]


def get_ui_strings(lang):
    """Return full UI translation dict with English fallback for any missing key."""
    base = dict(UI_TRANSLATIONS['en'])
    if lang != 'en' and lang in UI_TRANSLATIONS:
        base.update(UI_TRANSLATIONS[lang])
    return base


def localize_site_settings(settings_obj, lang):
    if settings_obj is None:
        return None
    fields = [
        'topbar_text', 'portal_kicker', 'site_name', 'site_tagline',
        'about_heading', 'about_paragraph_1', 'about_paragraph_2', 'about_paragraph_3',
        'about_card_title', 'does_kicker', 'does_heading', 'does_subheading',
        'footer_about', 'footer_credits_title', 'footer_credits_details', 'footer_copyright',
    ]
    data = {f: getattr(settings_obj, f, '') for f in fields}
    if lang != 'en' and lang in SITE_SETTINGS_TRANSLATIONS:
        for k, v in SITE_SETTINGS_TRANSLATIONS[lang].items():
            if v:
                data[k] = v
    return data


def localize_hero_slides(slides, lang):
    result = []
    for sl in slides:
        item = {
            'id': sl.id,
            'kicker': sl.kicker,
            'title': sl.title,
            'highlight_text': sl.highlight_text,
            'description': sl.description,
            'primary_btn_text': sl.primary_btn_text,
            'primary_btn_url': sl.primary_btn_url,
            'secondary_btn_text': sl.secondary_btn_text,
            'secondary_btn_url': sl.secondary_btn_url,
            'theme': sl.theme,
            'badge_value': sl.badge_value,
            'badge_label': sl.badge_label,
            'order': sl.order,
        }
        if lang != 'en':
            tr = HERO_SLIDE_TRANSLATIONS.get(sl.order, {}).get(lang)
            if tr:
                item.update(tr)
        result.append(item)
    return result


class LocalizedCategory:
    """Lightweight proxy around Category with localized name."""

    def __init__(self, cat, lang):
        self._cat = cat
        self.id = cat.id
        self.slug = cat.slug
        self.total_count = cat.total_count
        self.icon = cat.icon
        if lang != 'en':
            self.name = CATEGORY_TRANSLATIONS.get(cat.slug, {}).get(lang, cat.name)
        else:
            self.name = cat.name


class LocalizedScheme:
    """Lightweight proxy around Scheme with localized fields and English fallback."""

    def __init__(self, scheme, lang):
        self._scheme = scheme
        self.id = scheme.id
        self.official_url = scheme.official_url
        self.is_new_update = scheme.is_new_update
        self.updated_at = scheme.updated_at
        self.max_income = scheme.max_income
        self.level = scheme.level
        self.target_group = scheme.target_group
        self.category = LocalizedCategory(scheme.category, lang)

        tr = SCHEME_TRANSLATIONS.get(scheme.title, {}).get(lang, {}) if lang != 'en' else {}
        self.title = tr.get('title', scheme.title)
        self.ministry = tr.get('ministry', scheme.ministry)
        self.benefits = tr.get('benefits', scheme.benefits)
        self.eligibility = tr.get('eligibility', scheme.eligibility)
        self.documents = tr.get('documents', scheme.documents)
        self.apply_procedure = tr.get('apply_procedure', scheme.apply_procedure)
        self.update_note = tr.get('update_note', scheme.update_note)

        self.level_display = LEVEL_TRANSLATIONS.get(scheme.level, {}).get(
            lang, scheme.get_level_display()
        )
        self.target_group_display = GROUP_TRANSLATIONS.get(scheme.target_group, {}).get(
            lang, scheme.get_target_group_display()
        )

    def get_level_display(self):
        return self.level_display

    def get_target_group_display(self):
        return self.target_group_display


def localize_category(cat, lang):
    return LocalizedCategory(cat, lang)


def localize_scheme(scheme, lang):
    return LocalizedScheme(scheme, lang)


def get_chatbot_strings(lang):
    return CHATBOT_STRINGS.get(lang, CHATBOT_STRINGS['en'])


def get_subscribe_strings(lang):
    return SUBSCRIBE_STRINGS.get(lang, SUBSCRIBE_STRINGS['en'])
