from django.apps import AppConfig
from django.conf import settings
import telegram

class AuthConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'authenticate'

class TelegramConfig(AppConfig):
    name = 'authentication'

    def ready(self):
        if not settings.DEBUG:
            bot = telegram.Bot(token=settings.TELEGRAM_BOT_TOKEN)
            bot.set_webhook(settings.TELEGRAM_WEBHOOK_URL)