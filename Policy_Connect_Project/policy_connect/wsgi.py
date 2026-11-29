import os
from django.core.wsgi import get_wsgi_application

# --- Section: WSGI Application Entry Point ---
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'policy_connect.settings')
application = get_wsgi_application()
