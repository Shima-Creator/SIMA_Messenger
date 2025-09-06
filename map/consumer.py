import json
import re

# from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer
from django.contrib.auth.models import AnonymousUser
from datetime import datetime

from authenticate.models import Messages, Chats


class CustomConsumer(AsyncWebsocketConsumer):
    async def connect(self):
        # Проверяем наличие channel_layer
        if not hasattr(self, 'channel_layer') or self.channel_layer is None:
            await self.close(code=4004)  # Произвольный код ошибки для отсутствия channel_layer
            return

        self.room_name = self.scope['url_route']['kwargs']['room_name']
        print(f"{self.room_name=}")

        self.room_group_name = f"chat_{self.room_name}"
        self.user = self.scope.get('user', AnonymousUser())
        print(f"{self.user=}")

        try:
            # Присоединяемся к группе
            await self.channel_layer.group_add(
                self.room_group_name,
                self.channel_name
            )
            await self.accept()
        except Exception as e:
            print(f"Ошибка подключения: {str(e)}")
            await self.close(code=4005)

    async def disconnect(self, close_code):
        # Покидаем группу, если channel_layer доступен
        if hasattr(self, 'channel_layer') and self.channel_layer is not None:
            try:
                await self.channel_layer.group_discard(
                    self.room_group_name,
                    self.channel_name
                )
            except Exception as e:
                print(f"Ошибка отключения: {str(e)}")

    async def receive(self, text_data=None, bytes_data=None):
        try:
            data = json.loads(text_data)

            if data.get('type') == 'auth':
                await self.handle_auth(data)
            elif data.get('type') == 'message':
                await self.handle_message(data)
            else:
                await self.send_error("Неизвестный тип сообщения")

        except json.JSONDecodeError:
            await self.send_error("Неверный формат JSON")
        except Exception as e:
            await self.send_error(f"Ошибка обработки: {str(e)}")

    # @sync_to_async
    # def get_chat_messages(self, room_name):
    #     try:
    #         room = Chats.objects.aget(chat_name=room_name)
    #         chat_messages = Messages.objects.filter(room=room).order_by('timestamp')
    #         messages = []
    #         for message in chat_messages:
    #             messages.append({
    #                 'content': message.content,
    #                 'sender': message.sender.username,
    #                 'timestamp': message.timestamp.isoformat()
    #             })
    #         return messages
    #     except Chats.DoesNotExist:
    #         return []

    async def handle_auth(self, data):
        """Обработка аутентификации"""
        if isinstance(self.user, AnonymousUser):
            await self.send_error("Требуется авторизация", code=4001)
            await self.close(code=4001)
        else:
            await self.send_success("Аутентификация успешна")
            # await self.accept()
            # history = self.get_chat_messages(self.room_name)
            # await self.send(text_data=json.dumps({
            #     'type': 'history',
            #     'messages': history
            # }))

    async def handle_message(self, data):
        """Обработка обычных сообщений"""
        if isinstance(self.user, AnonymousUser):
            await self.send_error("Требуется авторизация", code=4001)
            return

        message = data.get('message', '').strip()
        if not message:
            await self.send_error("Сообщение не может быть пустым")
            return

        try:
            room = await Chats.objects.aget(chat_name=self.room_name)

            new_message = await Messages.objects.acreate(
                room=room,
                content=message,
                sender=self.user,
                timestamp=datetime.now()
            )

            print(f"Сообщение сохранено в БД: {new_message.id}")

        except Chats.DoesNotExist:
            await self.send_error("Чат не найден")
            return
        except Exception as e:
            await self.send_error(f"Ошибка сохранения сообщения: {str(e)}")
            return

        await self.channel_layer.group_send(
            self.room_group_name, {
                'type': 'chat_message',
                'message': message,
                'username': self.user.username,
                'timestamp': datetime.now().isoformat()
            }
        )

    async def chat_message(self, event):
        """Отправка сообщения всем участникам комнаты"""
        await self.send(text_data=json.dumps({
            'type': 'message',
            'message': event['message'],
            'username': event['username'],
            'timestamp': event['timestamp']
        }))

    async def send_error(self, message, code=None):
        """Отправка сообщения об ошибке"""
        error_data = {
            'type': 'error',
            'message': message
        }
        if code:
            error_data['code'] = code
        await self.send(text_data=json.dumps(error_data))

    async def send_success(self, message):
        """Отправка успешного статуса"""
        await self.send(text_data=json.dumps({
            'type': 'success',
            'message': message
        }))