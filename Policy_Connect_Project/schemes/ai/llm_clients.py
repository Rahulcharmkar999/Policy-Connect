"""
External LLM API clients (Google Gemini and OpenAI ChatGPT) with automatic failover.
"""

import json
import time
import urllib.error
import urllib.request

from .knowledge_context import build_system_prompt
from .llm_config import get_llm_config, get_openai_config, log_ai_usage


def ask_gemini_api(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Call Google Gemini generateContent API with RAG context and conversation history."""
    cfg = get_llm_config()
    api_key = cfg['gemini_key']
    model = cfg['gemini_model']
    if not api_key:
        return None, None

    t0 = time.monotonic()
    system_prompt = build_system_prompt(lang, mode, rag_chunks or [])

    contents = []
    if isinstance(history, list):
        for item in history[-8:]:
            role = item.get('role')
            content = (item.get('content') or '').strip()
            if role in ('user', 'assistant') and content:
                contents.append({
                    'role': 'model' if role == 'assistant' else 'user',
                    'parts': [{'text': content}],
                })
    contents.append({'role': 'user', 'parts': [{'text': user_message}]})

    payload = json.dumps({
        'system_instruction': {'parts': [{'text': system_prompt}]},
        'contents': contents,
        'generationConfig': {'temperature': 0.4, 'maxOutputTokens': 600},
    }).encode('utf-8')

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    req = urllib.request.Request(url, data=payload, headers={'Content-Type': 'application/json'}, method='POST')

    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            candidates = body.get('candidates') or []
            if candidates:
                parts = (candidates[0].get('content') or {}).get('parts') or []
                text = "".join(p.get('text', '') for p in parts).strip()
                if text:
                    log_ai_usage('gemini', model, 'success', (time.monotonic() - t0) * 1000, user_message)
                    return text, 'gemini'
    except urllib.error.HTTPError as e:
        status = 'rate_limited' if e.code == 429 else ('invalid_key' if e.code in (401, 403) else 'error')
        log_ai_usage('gemini', model, status, (time.monotonic() - t0) * 1000, user_message, str(e))
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        log_ai_usage('gemini', model, 'error', (time.monotonic() - t0) * 1000, user_message, str(e))

    return None, None


def ask_chatgpt_api(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Call OpenAI Chat Completions API with RAG context and conversation history."""
    api_key, model = get_openai_config()
    if not api_key:
        return None, None

    t0 = time.monotonic()
    system_prompt = build_system_prompt(lang, mode, rag_chunks or [])

    messages = [{'role': 'system', 'content': system_prompt}]
    if isinstance(history, list):
        for item in history[-8:]:
            role = item.get('role')
            content = (item.get('content') or '').strip()
            if role in ('user', 'assistant') and content:
                messages.append({'role': role, 'content': content})
    messages.append({'role': 'user', 'content': user_message})

    payload = json.dumps({
        'model': model,
        'messages': messages,
        'temperature': 0.4,
        'max_tokens': 550,
    }).encode('utf-8')

    req = urllib.request.Request(
        'https://api.openai.com/v1/chat/completions',
        data=payload,
        headers={
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {api_key}',
        },
        method='POST',
    )

    try:
        with urllib.request.urlopen(req, timeout=18) as resp:
            body = json.loads(resp.read().decode('utf-8'))
            choices = body.get('choices') or []
            if choices:
                content = (choices[0].get('message') or {}).get('content', '').strip()
                if content:
                    log_ai_usage('openai', model, 'success', (time.monotonic() - t0) * 1000, user_message)
                    return content, 'openai'
    except urllib.error.HTTPError as e:
        status = 'rate_limited' if e.code == 429 else ('invalid_key' if e.code in (401, 403) else 'error')
        log_ai_usage('openai', model, status, (time.monotonic() - t0) * 1000, user_message, str(e))
    except (urllib.error.URLError, TimeoutError, ValueError, KeyError) as e:
        log_ai_usage('openai', model, 'error', (time.monotonic() - t0) * 1000, user_message, str(e))

    return None, None


def ask_configured_llm(user_message, lang='en', history=None, mode='simple', rag_chunks=None):
    """Route to Gemini or OpenAI according to AI_PROVIDER setting, with automatic failover."""
    cfg = get_llm_config()
    provider = cfg['provider']
    order = ['openai', 'gemini'] if provider == 'openai' else ['gemini', 'openai']

    for p in order:
        if p == 'gemini' and cfg['gemini_key']:
            reply, src = ask_gemini_api(user_message, lang=lang, history=history, mode=mode, rag_chunks=rag_chunks)
            if reply:
                return reply, src
        elif p == 'openai' and cfg['openai_key']:
            reply, src = ask_chatgpt_api(user_message, lang=lang, history=history, mode=mode, rag_chunks=rag_chunks)
            if reply:
                return reply, src
    return None, None
