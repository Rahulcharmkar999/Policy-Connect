from django.urls import path
from . import views, dashboard_views

urlpatterns = [
    # --- Section: Public Pages ---
    path('', views.index, name='index'),
    path('category/<slug:category_slug>/', views.category_detail, name='category_detail'),
    path('scheme/<int:scheme_id>/', views.scheme_detail, name='scheme_detail'),

    # --- Section: Public JSON APIs ---
    path('api/schemes/', views.api_schemes, name='api_schemes'),
    path('api/subscribe/', views.api_subscribe, name='api_subscribe'),
    path('api/chatbot/', views.api_chatbot, name='api_chatbot'),
    path('api/chatbot/history/', views.api_chatbot_history, name='api_chatbot_history'),
    path('api/chatbot/feedback/', views.api_chatbot_feedback, name='api_chatbot_feedback'),
    path('api/set-language/', views.api_set_language, name='api_set_language'),

    # --- Section: Authentication & Dashboards ---
    path('login/', dashboard_views.user_login, name='user_login'),
    path('register/', dashboard_views.user_register, name='user_register'),
    path('logout/', dashboard_views.user_logout, name='user_logout'),
    path('user-dashboard/', dashboard_views.user_dashboard, name='user_dashboard'),
    path('admin-dashboard/', dashboard_views.admin_dashboard, name='admin_dashboard'),
    path('api/toggle-save/<int:scheme_id>/', dashboard_views.api_toggle_save, name='api_toggle_save'),
]
