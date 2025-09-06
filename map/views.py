# import JsonParser as JsonParser
import datetime

from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, F
from django.http import JsonResponse, HttpResponse, HttpResponseForbidden
from django.shortcuts import render, redirect, get_object_or_404
from django.views import generic, View
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.views.generic import CreateView, UpdateView, DeleteView
from django.views.generic.edit import FormMixin
from rest_framework.views import APIView
from rest_framework.response import Response

from authenticate.forms import UpdateUserForm, CommentForm, ChatPhotoAddForm, NewsForm
from authenticate.models import CustomUser, Friends, Chats, News, Comments, LikeDislike, NewsImages

from django.core.exceptions import ValidationError
import logging

from authenticate.serializers import NewsSerializer

logger = logging.getLogger(__name__)


# Create your views here.
class MainView(LoginRequiredMixin, FormMixin, generic.ListView):
    model = News
    template_name = 'main.html'
    context_object_name = 'news'
    form_class = CommentForm
    # success_url = ''

    def get_queryset(self):
        user = self.request.user
        all_friends = Friends.objects.filter(Q(user_from=user, status=Friends.ACCEPTED) |
                                             Q(friend_user=user, status=Friends.ACCEPTED)
                                             ).select_related('user_from', 'friend_user')

        friends = []

        for friend in all_friends:
            if friend.user_from == user:
                friends.append(friend.friend_user)
            else:
                friends.append(friend.user_from)

        friends.append(user)

        return News.objects.filter(sender__in=friends).order_by('-created_at')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form'] = NewsForm()
        return context


# class FriendsView(LoginRequiredMixin, generic.ListView):
#     model = CustomUser
#     template_name = 'friends.html'
#     context_object_name = 'users'
#
#     def get_context_data(self, *, object_list=None, **kwargs):
#         context = super().get_context_data(**kwargs)
#         all_friends = Friends.objects.filter(
#             Q(friend_user=self.request.user, status=Friends.ACCEPTED) |
#             Q(user_from=self.request.user, status=Friends.ACCEPTED)
#         ).select_related('user_from', 'friend_user')
#         friends = []
#
#         for friend in all_friends:
#             if friend.user_from == self.request.user:
#                 friends.append(friend.friend_user)
#             else:
#                 friends.append(friend.user_from)
#
#         exclude_users = [friend.id for friend in friends]
#         exclude_users.append(self.request.user.id)
#         # context['users'] = CustomUser.objects.all().exclude(id__in=exclude_users)
#         context['friends'] = friends
#         context['existing_requests'] = Friends.objects.filter(user_from=self.request.user,
#                                                status=Friends.PENDING).values_list('friend_user_id', flat=True)
#         context['requests_from_other'] = Friends.objects.filter(friend_user=self.request.user,
#                                                  status=Friends.PENDING)
#
#     def get_queryset(self):
#         all_friends = Friends.objects.filter(
#             Q(friend_user=self.request.user, status=Friends.ACCEPTED) |
#             Q(user_from=self.request.user, status=Friends.ACCEPTED)
#         ).select_related('user_from', 'friend_user')
#         friends = []
#
#         for friend in all_friends:
#             if friend.user_from == self.request.user:
#                 friends.append(friend.friend_user)
#             else:
#                 friends.append(friend.user_from)
#
#         exclude_users = [friend.id for friend in friends]
#         exclude_users.append(self.request.user.id)
#
#         return CustomUser.objects.all().exclude(id__in=exclude_users)


class ProfileView(View):
    def get(self, request, person: str=''):
        if request.user.is_authenticated:
            if person:
                person_profile = CustomUser.objects.get(username=person)
                return render(request, 'profile.html', {'user': request.user, 'person': person_profile})

            else:
                user = request.user
                form = UpdateUserForm(instance=request.user)
                return render(request, 'profile.html', {'user': user, 'form': form})

        else:

            user = {'username': 'unknown',
                    'first_name': 'unknown',
                    'last_name': 'unknown',
                    'last_login': 'unknown',
                    'email': 'unknown',
                    'phone_number': 'unknown',
                    'profile_pic': 'unknown'}

            return render(request, 'profile.html', {'user': user})

    def post(self, request):
        user = request.user

        post_data = request.POST.copy()

        if 'first_name' not in post_data:
            post_data['first_name'] = user.first_name
        if 'last_name' not in post_data:
            post_data['last_name'] = user.last_name
        if 'email' not in post_data:
            post_data['email'] = user.email
        if 'phone_number' not in post_data:
            post_data['phone_number'] = user.phone_number
        if 'profile_pic' not in post_data:
            post_data['profile_pic'] = user.profile_pic

        form = UpdateUserForm(post_data, request.FILES, instance=user)

        if form.is_valid():
            updated_user = form.save(commit=False)

            updated_user.save()

            return redirect('profile')
        else:
            logger.error("Form errors: %s", form.errors)
            logger.error("POST data: %s", request.POST)
            logger.error("FILES: %s", request.FILES)

            form = UpdateUserForm(instance=request.user)

        return render(request, 'profile.html', {'form': form})


class ProfileCreateView(CreateView):
    model = CustomUser
    fields = ['username', 'password', 'email']
    success_url = '/profile/'


class ProfileUpdateView(UpdateView):
    model = CustomUser
    fields = ['username', 'password', 'email']
    success_url = '/profile/'


class ProfileDeleteView(DeleteView):
    model = CustomUser
    fields = ['username', 'password', 'email']
    success_url = '/profile/'


class ChatsView(LoginRequiredMixin, View):
    def get(self, request, room_name: str = '0'):
        chats = Chats.objects.filter(members=request.user)

        if room_name != '0':
            current_chat, created = Chats.objects.get_or_create(chat_name=room_name)

            if created:
                friend_id = int(request.GET.get('member_id'))

                if friend_id:
                    friend = get_object_or_404(CustomUser, id=friend_id)

                    if friend:
                        current_chat.members.add(request.user, friend)
                        room_name.replace(' ', '_')

            return render(request, 'chats.html', {'chats': chats,
                                                  'room_name': room_name,
                                                  'current_chat': current_chat})

        return render(request, 'chats.html', {'chats': chats,
                                              'room_name': room_name})



class ChatCreateView(CreateView):
    pass


class ChatUpdateView(UpdateView):
    pass


class ChatDeleteView(DeleteView):
    pass


class FriendsListView(LoginRequiredMixin, generic.ListView):
    template_name = 'friends.html'
    context_object_name = 'friends'

    def get_queryset(self):
        # Получаем всех принятых друзей
        all_friends = Friends.objects.filter(
            Q(friend_user=self.request.user, status=Friends.ACCEPTED) |
            Q(user_from=self.request.user, status=Friends.ACCEPTED)
        ).select_related('user_from', 'friend_user')

        friends_list = []
        for friend in all_friends:
            if friend.user_from == self.request.user:
                friends_list.append(friend.friend_user)
            else:
                friends_list.append(friend.user_from)

        return friends_list

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        # Получаем список друзей из get_queryset
        friends = self.get_queryset()

        # Исключаемые пользователи (друзья + текущий пользователь)
        exclude_users = [friend.id for friend in friends]
        exclude_users.append(self.request.user.id)

        # Исходящие запросы в друзья
        context['existing_requests'] = Friends.objects.filter(
            user_from=self.request.user,
            status=Friends.PENDING
        ).values_list('friend_user_id', flat=True)

        # Входящие запросы в друзья
        context['requests_from_other'] = Friends.objects.filter(
            friend_user=self.request.user,
            status=Friends.PENDING
        )

        # Пользователи, которые еще не друзья
        context['users'] = CustomUser.objects.all().exclude(id__in=exclude_users)

        return context


@login_required
def add_friend(request):
    if request.method == 'POST':
        user = request.user
        friend_id = request.POST.get('friend_id')

        try:
            friend_user = CustomUser.objects.get(id=friend_id)

            if not Friends.objects.filter(user_from=user, friend_user=friend_user).exists():
                Friends.objects.create(
                    user_from=user,
                    friend_user=friend_user,
                    status=Friends.PENDING
                )
                print('Запрос на добавление в друзья отправлен!')

            else:
                print('Запрос уже был отправлен ранее')

        except CustomUser.DoesNotExist:
            print('Пользователь не найден')

    return redirect('friends')


@login_required
def accept_friendship(request):
    if request.method == 'POST':
        user = request.user.id
        friend_id = request.POST.get('friend_request_id')

        try:
            # Находим запрос на дружбу
            friendship = Friends.objects.get(
                user_from_id=friend_id,
                friend_user=request.user,
                status=Friends.PENDING  # предполагается, что у вас есть статус "ожидание"
            )

            # Подтверждаем дружбу
            friendship.status = Friends.ACCEPTED
            friendship.save()

            print('Запрос в друзья принят!')
        except Friends.DoesNotExist:
            print('Запрос на дружбу не найден')

    return redirect('friends')


@login_required
def delete_friend(request):
    user = request.user

    friend_id = request.POST.get('friend_delete_id')

    Friends.objects.get(Q(user_from=friend_id, friend_user=user.id) |
                        Q(user_from=user.id, friend_user=friend_id)).delete()

    return redirect('friends')


@login_required
def add_comment(request):
    if request.method == 'POST':
        form = CommentForm(request.POST)
        news_id = request.POST.get('news_id')

        if not news_id:  # Проверка наличия news_id
            return redirect('index')

        try:
            news = News.objects.get(id=news_id)
        except News.DoesNotExist:
            return redirect('index')

        if form.is_valid():
            comment = form.save(commit=False)
            comment.sender = request.user
            comment.new = news
            comment.save()
        return redirect('index')
# Settings


def options_view(request):
    return render(request, 'options.html')


def account_options_view(request):
    return render(request, 'options/account_options.html')


def voice_options_view(request):
    return render(request, 'options/voice_options.html')


def private_options_view(request):
    return render(request, 'options/private_options.html')


def chat_options_view(request):
    return render(request, 'options/chat_options.html')


def folders_options_view(request):
    return render(request, 'options/folders_options.html')


def camera_options_view(request):
    return render(request, 'options/camera_options.html')


def battery_options_view(request):
    return render(request, 'options/battery_options.html')


def language_options_view(request):
    return render(request, 'options/language_options.html')


def app_info_view(request):
    return render(request, 'options/app_info.html')


@require_POST
def add_like(request, news_id):
    return handle_reaction(request, news_id, True)


@require_POST
def add_dislike(request, news_id):
    return handle_reaction(request, news_id, False)


@login_required
def handle_reaction(request, news_id, is_like):
    user = request.user

    news = News.objects.get(id=news_id)

    reaction, created = LikeDislike.objects.get_or_create(user=user,
                                                          post=news,
                                                          defaults={'like': is_like})

    if not created:
        # Если реакция существует
        if reaction.like == is_like: # Если нажал на ту же кнопку
            reaction.delete()
            if is_like:
                news.likes_count = max(0, news.likes_count - 1)
            else:
                news.dislikes_count = max(0, news.dislikes_count - 1)
        else:
            reaction.like = is_like
            reaction.save()
            if is_like:
                news.likes_count += 1
                news.dislikes_count = max(0, news.dislikes_count - 1)
            else:
                news.dislikes_count += 1
                news.likes_count = max(0, news.likes_count - 1)

    else:

        if is_like:
            news.likes_count += 1
        else:
            news.dislikes_count += 1

    news.save()

    return JsonResponse({
        'status': 'success',
        'likes_count': news.likes_count,
        'dislikes_count': news.dislikes_count
    })


@login_required
def add_member(request, room_name, member_id):
    room = Chats.objects.get(chat_name=room_name)
    member = CustomUser.objects.get(id=member_id)

    room.members.add(member)

    pass


@login_required
def delete_member(request, room_name, member_id):
    pass


@login_required
def change_chat_name(request, room_name):
    if request.method == 'POST':
        new_chat_name = request.POST.get('new-chat-name')

        if not new_chat_name:
            return JsonResponse({'status': 'error', 'message': 'Chat name cannot be empty'}, status=400)

        try:
            # Получаем чат, который принадлежит пользователю и имеет текущее имя
            chat = Chats.objects.get(chat_name=room_name, members=request.user)

            # Проверяем, не существует ли уже чат с таким именем у этого пользователя
            if Chats.objects.filter(chat_name=new_chat_name, members=request.user).exists():
                return JsonResponse({'status': 'error', 'message': 'Chat with this name already exists'},
                                    status=400)

            # Меняем имя и сохраняем
            chat.chat_name = new_chat_name
            chat.save()

            return redirect('chats')

        except Chats.DoesNotExist:
            return redirect('chats')
        except Exception as e:
            return redirect('chats')

# @login_required
# def add_chat_photo(request):
#     if request.method == 'GET':
#         form = ChatPhotoAddForm()
#         return render(request, 'add_photo.html', {'form': form})
#
#     if request.method == 'POST':
#         # chat = Chats.objects.get(id=14)
#         form = ChatPhotoAddForm(request.POST, request.FILES, instance=chat)
#         if form.is_valid():
#             form.save()
#             return HttpResponse({'chat': chat})
#         return HttpResponse({'chat': chat})


# @login_required
# def get_chat(request, room_name: str = '0'):
#     chat = get_object_or_404(Chats, room_name)
#     return {'get_chat': chat}

@login_required
def create_post(request):
    if request.method == 'POST':
        form = NewsForm(request.POST, request.FILES)
        if form.is_valid():
            news = form.save(commit=False)
            news.sender = request.user
            news.save()
            images = request.FILES.getlist('images')
            for image in images:
                NewsImages.objects.create(news=news, image=image)

            return redirect('index')
        else:
            return JsonResponse({'status': 'failed'})


@login_required
def delete_post(request, news_id):
    post = get_object_or_404(News, id=news_id)
    if post.sender != request.user and not request.user.is_staff:
        return HttpResponseForbidden("У вас нет прав для удаления этого поста")

    try:
        post.delete()
        print("Пост успешно удален")
        # messages.success(request, "Пост успешно удален")
    except Exception as e:
        # messages.error(request, f"Ошибка при удалении поста: {str(e)}")
        print(f"Ошибка при удалении поста: {str(e)}")

    return redirect('index')


@login_required
def edit_post(request, news_id):
    # if request.method == 'GET':
    #     form = NewsForm(request)

    if request.method == 'POST':
        pass


#API
class APINewsList(APIView):
    def get(self, request):
        news = News.objects.all()
        serializer = NewsSerializer(news, many=True)
        return Response(serializer.data)

    def post(self):
        pass


class APINewsDetail(APIView):
    def get(self, request, news_id=1):
        try:
            news = News.objects.get(id=news_id)
        except News.DoesNotExist:
            return HttpResponse(status=404)

        if news:
            serializer = NewsSerializer(news)
            return Response(serializer.data)

    def post(self, request):
        pass

    #
    # if request.method == 'POST':
    #     data = JsonParser().parse(request)
    #     news_serializer = NewsSerializer(data=data)
    #     if news_serializer.is_valid():
    #         news_serializer.save()
    #         return JsonResponse(news_serializer.data, status=201)
    #     return JsonResponse(news_serializer.errors, status=400)