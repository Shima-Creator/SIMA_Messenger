from django.contrib import admin
from django.urls import path
from . import views


url_options = [
    path('account_options/', views.account_options_view, name='account-options'),
    path('voice_options/', views.voice_options_view, name='voice-options'),
    path('private_options/', views.private_options_view, name='private-options'),
    path('chat_options/', views.chat_options_view, name='chat-options'),
    path('folders_options/', views.folders_options_view, name='folders-options'),
    path('camera_options/', views.camera_options_view, name='camera-options'),
    path('battery_options/', views.battery_options_view, name='battery-options'),
    path('language_options/', views.language_options_view, name='language-options'),
    path('app_info/', views.app_info_view, name='app-info'),
]

url_friends = [
    path('', views. FriendsListView.as_view(), name='friends'),
    path('delete_friend/', views.delete_friend, name='delete_friend'),
    path('add_friend/', views.add_friend, name='add_friend'),
    # path('friends/add_chat/<int:friend_id>', views.add_chat, name='add_chat'),
    path('faccept_friendship/', views.accept_friendship, name='accept_friendship'),
]

url_profile = [
    path('', views.ProfileView.as_view(), name='profile'),
    path('<str:person>/', views.ProfileView.as_view(), name='person_profile'),
]

url_chats = [
    path('', views.ChatsView.as_view(), name='chats'),
    path('<str:room_name>/', views.ChatsView.as_view(), name='chat_room'),
    path('<str:room_name>/add_member/<int:member_id>', views.add_member, name='chat_add_member'),
    path('<str:room_name>/change_name', views.change_chat_name, name='change-chat-name'),

]

url_comments = [
    path('', views.add_comment, name='add_comment')
]

url_likes = [
    path('news/<int:news_id>/like', views.add_like, name='add_like'),
    path('news/<int:news_id>/dislike', views.add_dislike, name='add_dislike')
]

url_api = [
    path('news_api/', views.APINewsList.as_view(), name='api_news'),
    path('news_api/<int:news_id>', views.APINewsDetail.as_view(), name='api_news_one')
]

url_news = [
    path('add_post/', views.create_post, name='create-post'),
    path('delete_post/<int:news_id>', views.delete_post, name='delete-post'),
    path('edit_post/<int:news_id>', views.edit_post, name='edit-post')
]
