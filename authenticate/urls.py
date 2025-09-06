from django.urls import path
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView, TokenVerifyView
)

from authenticate.views import login_view, register_view, logout_view, telegram_verify_view, setup_telegram_2fa, \
    telegram_webhook

url_tokens = [
    path('', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('verify/', TokenVerifyView.as_view(), name='token_verify'),
]

url_auth = [
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('register/', register_view, name='register'),
    path('telegram-verify/', telegram_verify_view, name='telegram-verify'),
    path('setup-telegram-2fa/', setup_telegram_2fa, name='setup_telegram_2fa'),
    path('telegram-webhook/', telegram_webhook, name='telegram_webhook'),
]