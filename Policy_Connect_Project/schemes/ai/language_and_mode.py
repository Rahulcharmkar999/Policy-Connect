"""
Language auto-detection and adaptive response mode resolution for HelpAI.
"""

import re
from ..i18n import SUPPORTED_LANGUAGES

LANG_NAME_MAP = {item['code']: item['name'] for item in SUPPORTED_LANGUAGES}
LANG_NAME_MAP['hinglish'] = 'Hinglish (simple Hindi written in English/Roman script)'
LANG_NAME_MAP['bundeli'] = 'Bundeli / simple Hindi'

_HINGLISH_MARKERS = {
    'kya', 'hai', 'hain', 'kaise', 'mujhe', 'chahiye', 'batao', 'btao', 'yojana',
    'milega', 'milti', 'kitna', 'kitne', 'kaun', 'kon', 'kisan', 'mahila', 'ghar',
    'paisa', 'paise', 'madad', 'isme', 'iska', 'uska', 'mere', 'meri', 'hamare',
    'sarkari', 'form', 'bharna', 'kare', 'karen', 'samjhao', 'asaan', 'bhasha',
}
_BUNDELI_MARKERS = {'hamai', 'humai', 'kauno', 'kaha', 'kahe', 'maiya', 'bhaiya', 'batado', 'batayiye', 'hamaye'}


def detect_language(text, fallback_lang='en'):
    """Detect user's language (Hindi, Hinglish, Bundeli, regional scripts, or English)."""
    if not text or not text.strip():
        return fallback_lang or 'en'
    if re.search(r'[\u0900-\u097F]', text):
        low = text.lower()
        if any(w in low for w in ['आहे', 'तुम्ही', 'माझ्या', 'कसे', 'माहिती', 'योजनेचे']):
            return 'mr'
        return 'hi'
    if re.search(r'[\u0B80-\u0BFF]', text):
        return 'ta'
    if re.search(r'[\u0C00-\u0C7F]', text):
        return 'te'
    if re.search(r'[\u0980-\u09FF]', text):
        return 'bn'
    if re.search(r'[\u0A80-\u0AFF]', text):
        return 'gu'
    if re.search(r'[\u0C80-\u0CFF]', text):
        return 'kn'
    if re.search(r'[\u0D00-\u0D7F]', text):
        return 'ml'
    if re.search(r'[\u0A00-\u0A7F]', text):
        return 'pa'

    words = set(re.findall(r'[a-z]+', text.lower()))
    if words & _BUNDELI_MARKERS:
        return 'bundeli'
    if len(words & _HINGLISH_MARKERS) >= 1:
        return 'hinglish'
    return fallback_lang if fallback_lang in LANG_NAME_MAP else 'en'


def resolve_response_mode(user_message, requested_mode='auto'):
    """Resolve effective response style ('simple', 'detailed', or 'technical')."""
    low = (user_message or '').lower()
    if any(k in low for k in ['explain simply', 'simple', 'asaan', 'easy', 'short answer', 'chhota', 'brief', 'samjhao']):
        return 'simple'
    if any(k in low for k in ['technically', 'technical', 'legal', 'policy depth', 'rules in depth']):
        return 'technical'
    if any(k in low for k in ['in detail', 'detail', 'detailed', 'full detail', 'vistar', 'poori jankari', 'with examples']):
        return 'detailed'

    if requested_mode in ('simple', 'detailed', 'technical'):
        return requested_mode

    detected = detect_language(user_message)
    if detected in ('hinglish', 'bundeli') or len(user_message.split()) <= 6:
        return 'simple'
    if any(k in low for k in ['eligibility', 'criteria', 'exclusions', 'procedure', 'documents', 'income ceiling', 'guidelines', 'compare']):
        return 'detailed'
    return 'simple'
