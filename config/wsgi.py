import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# ИСПРАВЛЕНО: убрано лишнее подчёркивание перед get_wsgi_application()
application = get_wsgi_application()
