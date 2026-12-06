"""
LLM provider configuration (.env / settings) and AI usage logging for HelpAI.
"""

import os
from pathlib import Path
from django.conf import settings

from ..models import AIUsageLog


def read_dotenv_vars():
    """Read key=value pairs from local .env files if present."""
    env_vars = {}
    for env_path in (Path(settings.BASE_DIR) / '.env', Path(settings.BASE_DIR).parent / '.env'):
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding='utf-8').splitlines():
                    line = line.strip()
                    if not line or line.startswith('#') or '=' not in line:
                        continue
                    k, v = line.split('=', 1)
                    env_vars[k.strip()] = v.strip().strip('"').strip("'")
            except OSError:
                pass
    return env_vars


def get_llm_config():
    """Return configured LLM provider credentials from environment, settings, or .env."""
    dotenv = read_dotenv_vars()
    provider = (os.environ.get('AI_PROVIDER') or dotenv.get('AI_PROVIDER') or 'auto').strip().lower()
    gemini_key = os.environ.get('GEMINI_API_KEY') or dotenv.get('GEMINI_API_KEY') or ''
    gemini_model = os.environ.get('GEMINI_MODEL') or dotenv.get('GEMINI_MODEL') or 'gemini-2.0-flash'
    openai_key = (
        os.environ.get('OPENAI_API_KEY')
        or getattr(settings, 'OPENAI_API_KEY', '')
        or dotenv.get('OPENAI_API_KEY')
        or ''
    )
    openai_model = (
        os.environ.get('OPENAI_MODEL')
        or getattr(settings, 'OPENAI_MODEL', 'gpt-4o-mini')
        or dotenv.get('OPENAI_MODEL')
        or 'gpt-4o-mini'
    )
    return {
        'provider': provider,
        'gemini_key': gemini_key,
        'gemini_model': gemini_model,
        'openai_key': openai_key,
        'openai_model': openai_model,
    }


def get_openai_config():
    """Read OPENAI_API_KEY and OPENAI_MODEL from env, settings, or local .env file."""
    cfg = get_llm_config()
    return cfg['openai_key'], cfg['openai_model']


def log_ai_usage(provider, model_name, status, latency_ms, query_preview, error_message=''):
    """Persist an AIUsageLog entry safely without interrupting user responses."""
    try:
        AIUsageLog.objects.create(
            provider=provider,
            model_name=model_name[:80],
            status=status,
            latency_ms=max(0, int(latency_ms)),
            error_message=(error_message or '')[:300],
            query_preview=(query_preview or '')[:200],
        )
    except Exception:
        pass
