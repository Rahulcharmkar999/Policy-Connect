from django.urls import path
from .views import (
    admin_dashboard_page,
    auth_pages,
    category_page,
    chatbot_api,
    home_page,
    monitoring_views,
    scheme_detail_page,
    scheme_search_api,
    user_dashboard_page,
)

urlpatterns = [
    # --- Section: Public Pages ---
    path('', home_page.index, name='index'),
    path('category/<slug:category_slug>/', category_page.category_detail, name='category_detail'),
    path('scheme/<int:scheme_id>/', scheme_detail_page.scheme_detail, name='scheme_detail'),
    path('update-history/', monitoring_views.update_history, name='update_history'),

    # --- Section: Public JSON APIs ---
    path('api/schemes/', scheme_search_api.api_schemes, name='api_schemes'),
    path('api/live-updates/', scheme_search_api.api_live_updates, name='api_live_updates'),
    path('api/subscribe/', scheme_search_api.api_subscribe, name='api_subscribe'),
    path('api/chatbot/', chatbot_api.api_chatbot, name='api_chatbot'),
    path('api/chatbot/history/', chatbot_api.api_chatbot_history, name='api_chatbot_history'),
    path('api/chatbot/feedback/', chatbot_api.api_chatbot_feedback, name='api_chatbot_feedback'),
    path('api/set-language/', scheme_search_api.api_set_language, name='api_set_language'),
    path('api/updates/poll/', monitoring_views.api_updates_poll, name='api_updates_poll'),

    # --- Section: Authentication & Dashboards ---
    path('login/', auth_pages.user_login, name='user_login'),
    path('register/', auth_pages.user_register, name='user_register'),
    path('logout/', auth_pages.user_logout, name='user_logout'),
    path('user-dashboard/', user_dashboard_page.user_dashboard, name='user_dashboard'),
    path('admin-dashboard/', admin_dashboard_page.admin_dashboard, name='admin_dashboard'),
    path('api/toggle-save/<int:scheme_id>/', user_dashboard_page.api_toggle_save, name='api_toggle_save'),
]