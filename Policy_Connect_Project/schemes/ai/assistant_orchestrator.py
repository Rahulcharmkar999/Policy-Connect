"""
Main HelpAI Assistant Orchestrator.

Coordinates language detection, response mode selection, RAG context retrieval,
configured LLM calls (Gemini/OpenAI), and local fallback responses.
"""

import time

from ..i18n import get_chatbot_strings, localize_scheme
from ..rag_engine import retrieve_context
from .fallback_responder import BASIC_QA_STRINGS, fallback_assistant_reply
from .knowledge_context import find_relevant_schemes
from .language_and_mode import LANG_NAME_MAP, detect_language, resolve_response_mode
from .llm_clients import ask_configured_llm
from .llm_config import log_ai_usage


def get_assistant_response(user_message, lang='en', history=None, response_mode='auto', chat_lang='auto'):
    """
    Main entry point called by `api_chatbot`.
    Uses RAG retrieval + configured LLM (Gemini / OpenAI) with adaptive modes,
    language auto-detection, and automatic RAG-grounded local fallback.
    """
    t0 = time.monotonic()
    msg = (user_message or '').strip()
    detected_lang = detect_language(msg, fallback_lang=lang) if chat_lang in ('auto', '', None) else chat_lang
    ui_lang = detected_lang if detected_lang in LANG_NAME_MAP else lang
    bot_str = get_chatbot_strings(ui_lang if ui_lang in BASIC_QA_STRINGS else lang)

    if not msg:
        return {
            'reply': bot_str['empty'],
            'schemes': [],
            'sources': [],
            'detected_lang': ui_lang,
            'mode': 'simple',
            'source': 'local',
            'is_unanswered': False,
        }

    effective_mode = resolve_response_mode(msg, requested_mode=response_mode)
    matched = find_relevant_schemes(msg, lang, limit=3)

    if not matched and isinstance(history, list):
        for item in reversed(history):
            prev_text = (item.get('content') or '').strip()
            if prev_text:
                matched = find_relevant_schemes(prev_text, lang, limit=3)
                if matched:
                    break

    rag_chunks = retrieve_context(msg, top_k=4)
    ai_reply, llm_source = ask_configured_llm(
        msg, lang=ui_lang, history=history, mode=effective_mode, rag_chunks=rag_chunks
    )

    is_unanswered = False
    if ai_reply:
        reply = ai_reply
        source = llm_source
    else:
        reply, is_unanswered = fallback_assistant_reply(
            msg, matched, lang=ui_lang, mode=effective_mode, rag_chunks=rag_chunks
        )
        source = 'rag-fallback'
        log_ai_usage(
            'local',
            'tfidf-rag',
            'fallback',
            (time.monotonic() - t0) * 1000,
            msg,
            'No external LLM key configured or API unavailable' if not is_unanswered else 'Unanswered query in fallback',
        )

    scheme_cards = []
    for s in matched:
        ls = localize_scheme(s, lang)
        scheme_cards.append({
            'id': s.id,
            'title': ls.title,
            'official_url': s.official_url,
            'level': ls.level_display,
        })

    sources = [
        {
            'title': ch['title'],
            'official_url': ch.get('official_url', ''),
            'source_doc': ch.get('source_doc', ''),
            'verified_date': ch.get('verified_date', ''),
        }
        for ch in rag_chunks[:3]
        if ch.get('score', 0) >= 0.1
    ]

    return {
        'reply': reply,
        'schemes': scheme_cards,
        'sources': sources,
        'detected_lang': ui_lang,
        'mode': effective_mode,
        'source': source,
        'is_unanswered': is_unanswered,
    }
