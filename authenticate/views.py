from logging import exception
import random

import telegram
from asgiref.sync import async_to_sync, sync_to_async
from django.conf import settings
from django.contrib.auth import login, authenticate, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.contrib import messages
from django.utils.translation import gettext_lazy as _
from django.template.context_processors import request
from django.views.decorators.csrf import csrf_exempt
from django_extensions.management.commands.graph_models import retheme
from django_otp.plugins.otp_totp.models import TOTPDevice
from django_otp import login as otp_login
from telegram.request import HTTPXRequest


from authenticate.forms import RegisterForm, LoginForm, TelegramVerificationForm
from authenticate.models import TelegramDevice, CustomUser, News
from src.settings import TELEGRAM_BOT_TOKEN


bot = telegram.Bot(token=TELEGRAM_BOT_TOKEN,
                   request=HTTPXRequest(http_version="1.1"))

# bot.set_webhook('http://127.0.0.1:8000/telegram-webhook/')


def register_view(request):
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('profile')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form':form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('profile')

    if request.method == 'POST':
        form = LoginForm(request=request, data=request.POST)

        if form.is_valid():

            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(username=username, password=password)

            if user is not None:
                try:
                    telegram_device = TelegramDevice.objects.get(user=user, verified=True)

                    if telegram_device.verified:
                        code = str(random.randint(100000, 999999))

                        request.session['verification_code'] = code
                        request.session['user_id'] = user.id

                        try:
                            async_to_sync(bot.send_message)(
                                chat_id=telegram_device.chat_id,
                                text=f"Ваш код подтверждения: {code}"
                            )
                            return redirect('telegram-verify')

                        except Exception as e:
                            return render(
                                request,
                                'login.html',
                                {'error': f'Ошибка отправки кода в Telegram: {e}', 'form': form}
                            )

                except TelegramDevice.DoesNotExist:
                    login(request, user)
                    messages.success(request, _("Вход выполнен успешно!"))
                    return redirect('profile')

            else:
                messages.error(request, _("Неверный логин или пароль!"))
                return redirect('login')

        print(form.error_messages)

        # Если форма невалидна, возвращаем её с ошибками
        return render(request, 'login.html', {'form': form})

    else:  # GET-запрос
        form = LoginForm()
        return render(request, 'login.html', {'form': form})


def telegram_verify_view(request):
    if 'user_id' not in request.session:
        return redirect('login')

    if request.method == 'POST':
        form = TelegramVerificationForm(request.POST)
        if form.is_valid():
            code = form.cleaned_data['code']
            if code == request.session.get('verification_code'):
                user_id = request.session['user_id']
                user = CustomUser.objects.get(id=user_id)

                device = TOTPDevice.objects.create(user=user, confirmed=True)
                otp_login(request, device)

                del request.session['verification_code']
                del request.session['user_id']

                login(request, user)
                return redirect('profile')

            else:
                form.add_error('code', 'Неверный код')

    else:
        form = TelegramVerificationForm()

    return render(request, 'telegram_verify.html', {'form':form})

@login_required
def setup_telegram_2fa(request):
    if request.method == 'POST':
        user, create = TelegramDevice.objects.get_or_create(
            user=request.user,
            defaults={'verified': False}
        )

        # user = TelegramDevice.objects.get(user=request.user)

        code = user.generate_verification_code()

        # return redirect('profile')

        return render(request, 'setup_telegram_2fa.html', {'code':code,
                                                                            'bot_username': '@SimaAuthBot'})

    return render(request, 'setup_telegram_2fa.html')


@csrf_exempt
def telegram_webhook(request):
    if request.method == 'POST':
        try:
            # Преобразуем тело запроса в словарь
            import json
            update_data = json.loads(request.body.decode('utf-8'))

            # Десериализуем Update
            update = telegram.Update.de_json(update_data, bot)

            print(f"Received update: {update}")  # Логирование

            if update.message:
                chat_id = update.message.chat.id
                text = update.message.text

                if text and text.startswith('/start'):
                    code = text.split()[1] if len(text.split()) > 1 else None

                    if code:
                        try:
                            device = TelegramDevice.objects.get(
                                verification_code=code,
                                verified=False
                            )
                            device.chat_id = chat_id
                            device.verified = True
                            device.verification_code = None
                            device.save()

                            async_to_sync(bot.send_message)(
                                chat_id=chat_id,
                                text="✅ Ваш аккаунт успешно привязан!\n"
                                     "Теперь при входе вы будете получать код подтверждения здесь."
                            )

                        except TelegramDevice.DoesNotExist:
                            async_to_sync(bot.send_message)(
                                chat_id=chat_id,
                                text="❌ Неверный код привязки. Пожалуйста, попробуйте снова."
                            )

            return JsonResponse({'status': 'ok'})

        except json.JSONDecodeError as e:
            print(f"JSON decode error: {e}")
            return JsonResponse({'status': 'error', 'details': 'Invalid JSON'}, status=400)
        except Exception as e:
            print(f"Error processing update: {e}")
            return JsonResponse({'status': 'error', 'details': str(e)}, status=500)

    return JsonResponse({'status': 'method not allowed'}, status=405)

def logout_view(request):
    logout(request)

    if request.user.is_authenticated:
        messages.success(request, _("Выход успешно выполнен"))
    else:
        messages.info(request, _("Вы не были авторизованы"))

    redirect_url = getattr(settings, 'LOGOUT_REDIRECT_URL', 'index')

    return redirect(redirect_url)

@login_required
def generate_telegram_code(request):
    device, created = TelegramDevice.objects.get_or_create(user=request.user)
    code = device.generate_verification_code()

    return code

