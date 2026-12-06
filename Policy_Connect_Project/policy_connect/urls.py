import importlib.util
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

# --- Section: Root URL Routing ---
urlpatterns = [
    path('admin/', admin.site.urls),          # Django Admin panel
    path('', include('schemes.urls')),        # Main schemes application routes
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Fallback static serving for local development when DEBUG=False and whitenoise is not installed
if not settings.DEBUG and importlib.util.find_spec('whitenoise') is None and settings.STATICFILES_DIRS:
    urlpatterns += [
        re_path(r'^static/(?P<path>.*)$', serve, {'document_root': settings.STATICFILES_DIRS[0]}),
    ]
