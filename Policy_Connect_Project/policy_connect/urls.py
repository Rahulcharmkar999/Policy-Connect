from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import path, include

# --- Section: Root URL Routing ---
urlpatterns = [
    path('admin/', admin.site.urls),          # Django Admin panel
    path('', include('schemes.urls')),        # Main schemes application routes
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
