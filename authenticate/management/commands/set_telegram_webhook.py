from asgiref.sync import async_to_sync
from django.core.management.base import BaseCommand
from telegram import Bot
from django.conf import settings


class Command(BaseCommand):
    help = 'Устанавливает Telegram webhook'

    def handle(self, *args, **options):
        bot = Bot(token=settings.TELEGRAM_BOT_TOKEN)

        success = async_to_sync(bot.set_webhook)(
            settings.TELEGRAM_WEBHOOK_URL,
            drop_pending_updates=True,
            allowed_updates=["message"]
        )

        if success:
            self.stdout.write(self.style.SUCCESS('Webhook успешно установлен'))
            self.stdout.write(f'URL: {settings.TELEGRAM_WEBHOOK_URL}')
        else:
            self.stdout.write(self.style.ERROR('Ошибка установки webhook'))