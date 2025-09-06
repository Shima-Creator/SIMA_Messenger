from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.models import User
from django import forms
from rest_framework.exceptions import ValidationError

from authenticate.models import CustomUser, Comments, Chats, News, NewsImages
from multiupload.fields import MultiFileField


class RegisterForm(UserCreationForm):
    email = forms.EmailField(max_length=254, help_text='Обязательное поле. Введите email.')

    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'password1', 'password2')


class LoginForm(AuthenticationForm):
    username = forms.CharField(label='Имя пользователя')
    password = forms.CharField(label='Пароль', widget=forms.PasswordInput)

    def clean(self):
        cleaned_data = super().clean()
        return cleaned_data

class UpdateUserForm(forms.ModelForm):
    class Meta:
        model = CustomUser
        fields = ('first_name', 'last_name',
                  'email', 'profile_pic', 'phone_number')

        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            self.user = kwargs.pop('user', None)

        widgets = {
            'profile_pic': forms.FileInput(attrs={'accept': 'image/*'}),
            'first_name': forms.TextInput(attrs={'placeholder': 'Введите имя'}),
            'last_name': forms.TextInput(attrs={'placeholder': 'Введите фамилию'}),
            'email': forms.EmailInput(attrs={'placeholder': 'Введите email'}),
            'phone_number': forms.TextInput(attrs={'placeholder': 'Введите телефон'}),
        }

class TelegramVerificationForm(forms.Form):
    code = forms.CharField(max_length=6, widget=forms.TextInput(attrs={'autofocus': True}))

class CommentForm(forms.ModelForm):
    class Meta:
        model = Comments
        fields = ['comment']


class ChatPhotoAddForm(forms.ModelForm):
    class Meta:
        model = Chats
        fields = ['chat_photo']


class NewsForm(forms.ModelForm):
    images = MultiFileField(min_num=0, max_num=10, required=False)

    class Meta:
        model = News
        fields = ['title', 'content']
