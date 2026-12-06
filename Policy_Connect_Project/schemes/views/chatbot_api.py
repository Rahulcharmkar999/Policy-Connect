"""
HelpAI (Policy Connect Sahayak) Chatbot APIs.

Handles chat message queries with DB session memory, RAG, adaptive modes,
rate limiting, conversation history retrieval/clearing, and user feedback.
"""

import json
import uuid
from datetime import timedelta

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from ..ai import get_assistant_response
from ..i18n import get_request_language
from ..models import ChatMessage, ChatSession, UserFeedback
from .seed_initial_data import seed_initial_data


def _get_or_create_chat_session(request, requested_key=None):
    """Fetch or create a persistent ChatSession tied to the Django session or client key."""
    if not request.session.session_key:
        request.session.create()
    session_key = (requested_key or request.session.get('helpai_session_key') or '').strip()[:64]
    if not session_key:
        session_key = uuid.uuid4().hex
    request.session['helpai_session_key'] = session_key

    chat_session, _ = ChatSession.objects.get_or_create(
        session_key=session_key,
        defaults={'user': request.user if request.user.is_authenticated else None},
    )
    if request.user.is_authenticated and chat_session.user is None:
        chat_session.user = request.user
        chat_session.save(update_fields=['user'])
    return chat_session


@csrf_exempt
def api_chatbot(request):
    """Handle HelpAI chatbot queries with DB session memory, RAG, adaptive modes, and rate limiting."""
    seed_initial_data()
    lang = get_request_language(request)
    history = []
    response_mode = 'auto'
    chat_lang = 'auto'
    requested_key = None

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            msg = (data.get('message') or '').strip()
            history = data.get('history') or []
            response_mode = (data.get('response_mode') or 'auto').strip()
            chat_lang = (data.get('chat_lang') or 'auto').strip()
            requested_key = data.get('session_id')
        except Exception:
            msg = ''
    else:
        msg = request.GET.get('q', '').strip()

    if len(msg) > 1000:
        return JsonResponse({'error': 'Message too long (max 1000 characters).'}, status=400)

    chat_session = _get_or_create_chat_session(request, requested_key)
    if response_mode in ('auto', 'simple', 'detailed', 'technical') and chat_session.response_mode != response_mode:
        chat_session.response_mode = response_mode
        chat_session.save(update_fields=['response_mode'])
    if chat_lang and chat_session.preferred_language != chat_lang:
        chat_session.preferred_language = chat_lang[:20]
        chat_session.save(update_fields=['preferred_language'])

    # Basic per-session rate limit: max 25 user messages per minute
    one_min_ago = timezone.now() - timedelta(minutes=1)
    recent_count = ChatMessage.objects.filter(session=chat_session, role='user', created_at__gte=one_min_ago).count()
    if recent_count >= 25:
        return JsonResponse({
            'reply': 'Too many messages sent quickly. Please wait a few seconds before asking again.',
            'schemes': [],
            'sources': [],
            'session_id': chat_session.session_key,
            'source': 'rate-limit',
        }, status=429)

    if not history:
        recent_msgs = list(chat_session.messages.order_by('-created_at', '-id')[:8])
        recent_msgs.reverse()
        history = [{'role': m.role, 'content': m.content} for m in recent_msgs]

    result = get_assistant_response(
        msg, lang=lang, history=history, response_mode=response_mode, chat_lang=chat_lang
    )

    message_id = None
    if msg:
        ChatMessage.objects.create(
            session=chat_session,
            role='user',
            content=msg,
            detected_language=result.get('detected_lang', lang),
            response_mode=result.get('mode', response_mode),
        )
        bot_msg = ChatMessage.objects.create(
            session=chat_session,
            role='assistant',
            content=result['reply'],
            detected_language=result.get('detected_lang', lang),
            response_mode=result.get('mode', response_mode),
            source_type=result.get('source', 'local'),
            is_unanswered=bool(result.get('is_unanswered')),
            retrieved_sources=json.dumps(result.get('sources', [])),
        )
        message_id = bot_msg.id

    result['session_id'] = chat_session.session_key
    result['message_id'] = message_id
    return JsonResponse(result)


@csrf_exempt
def api_chatbot_history(request):
    """Fetch or clear HelpAI conversation history for the active ChatSession."""
    chat_session = _get_or_create_chat_session(request)
    if request.method == 'DELETE' or (request.method == 'POST' and request.GET.get('clear') == '1'):
        chat_session.messages.all().delete()
        return JsonResponse({'ok': True, 'session_id': chat_session.session_key, 'messages': []})

    msgs = [
        {
            'id': m.id,
            'role': m.role,
            'content': m.content,
            'mode': m.response_mode,
            'detected_lang': m.detected_language,
            'sources': json.loads(m.retrieved_sources) if m.retrieved_sources else [],
        }
        for m in chat_session.messages.order_by('created_at', 'id')[:40]
    ]
    return JsonResponse({
        'ok': True,
        'session_id': chat_session.session_key,
        'response_mode': chat_session.response_mode,
        'preferred_language': chat_session.preferred_language,
        'messages': msgs,
    })


@csrf_exempt
def api_chatbot_feedback(request):
    """Record helpful / not_helpful feedback on a specific HelpAI assistant message."""
    if request.method != 'POST':
        return JsonResponse({'ok': False, 'message': 'POST required'}, status=405)
    try:
        data = json.loads(request.body)
        msg_id = int(data.get('message_id'))
        rating = data.get('rating', '')
        comment = (data.get('comment') or '').strip()[:255]
    except Exception:
        return JsonResponse({'ok': False, 'message': 'Invalid payload'}, status=400)

    if rating not in ('helpful', 'not_helpful'):
        return JsonResponse({'ok': False, 'message': 'Invalid rating'}, status=400)

    chat_session = _get_or_create_chat_session(request)
    msg_obj = get_object_or_404(ChatMessage, id=msg_id, session=chat_session)
    UserFeedback.objects.create(
        message=msg_obj,
        session=chat_session,
        user=request.user if request.user.is_authenticated else None,
        rating=rating,
        comment=comment,
    )
    return JsonResponse({'ok': True})
