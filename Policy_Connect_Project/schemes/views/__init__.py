"""
Individual page and API view modules for Policy Connect.

Each module handles a single page or cohesive API endpoint group.
"""

from .admin_dashboard_page import admin_dashboard
from .auth_pages import user_login, user_logout, user_register
from .category_page import category_detail, get_category_banner
from .chatbot_api import api_chatbot, api_chatbot_feedback, api_chatbot_history
from .home_page import index
from .scheme_detail_page import scheme_detail
from .scheme_search_api import api_schemes, api_set_language, api_subscribe
from .user_dashboard_page import api_toggle_save, user_dashboard

__all__ = [
    'index',
    'category_detail',
    'get_category_banner',
    'scheme_detail',
    'api_schemes',
    'api_subscribe',
    'api_set_language',
    'api_chatbot',
    'api_chatbot_history',
    'api_chatbot_feedback',
    'user_login',
    'user_register',
    'user_logout',
    'user_dashboard',
    'api_toggle_save',
    'admin_dashboard',
]
