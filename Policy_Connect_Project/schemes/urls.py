from django.urls import path
from . import views

urlpatterns = [
    path('', views.index, name='index'),
    path('category/<slug:category_slug>/', views.category_detail, name='category_detail'),
    path('scheme/<int:scheme_id>/', views.scheme_detail, name='scheme_detail'),
    path('api/schemes/', views.api_schemes, name='api_schemes'),
    path('api/subscribe/', views.api_subscribe, name='api_subscribe'),
    path('api/chatbot/', views.api_chatbot, name='api_chatbot'),
    path('api/set-language/', views.api_set_language, name='api_set_language'),
]
