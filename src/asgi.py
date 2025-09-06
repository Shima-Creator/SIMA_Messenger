"""
ASGI config for src project.

It exposes the ASGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/asgi/
"""

import os
import django
from channels.auth import AuthMiddlewareStack
from django.core.asgi import get_asgi_application


os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'src.settings')

django.setup()

app = get_asgi_application()

from channels.routing import ProtocolTypeRouter, URLRouter
from map.routing import websocket_urlpatterns

application = ProtocolTypeRouter({
    'http': app,
    'websocket': AuthMiddlewareStack(URLRouter(
        websocket_urlpatterns
    ),)
})
