from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils.crypto import get_random_string
from django.db.models import Q, Count


class CustomUser(AbstractUser):
    profile_pic = models.ImageField(upload_to='profiles/', blank=True)
    phone_number = models.CharField(max_length=15, blank=True, null=True, verbose_name='Номер телефона')

    class Meta:
        verbose_name = 'Пользователь'
        verbose_name_plural = 'Пользователи'

    def __str__(self):
        return self.username

    def get_friends(self):
        return CustomUser.objects.filter(
            Q(friends_sent__friend_user=self, friends_sent__status=Friends.ACCEPTED) |
            Q(friends_received__user_from=self, friends_received__status=Friends.ACCEPTED)
        ).distinct()


class Friends(models.Model):
    PENDING = 'P'
    ACCEPTED = 'A'
    REJECTED = 'R'
    STATUS_CHOICES = [
        (PENDING, 'Pending'),
        (ACCEPTED, 'Accepted'),
        (REJECTED, 'Rejected')
    ]

    user_from = models.ForeignKey(CustomUser,
                                 related_name='main_user',
                                 on_delete=models.CASCADE)

    friend_user = models.ForeignKey(CustomUser,
                                 related_name='users_friend',
                                 on_delete=models.CASCADE)

    status = models.CharField(
        max_length=1,
        choices=STATUS_CHOICES,
        default=PENDING
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('user_from', 'friend_user')
        verbose_name = 'Дружба'
        verbose_name_plural = 'Дружеские связи'
        ordering = ['-created_at']


class TelegramDevice(models.Model):
    user = models.OneToOneField(CustomUser, on_delete=models.CASCADE)
    chat_id = models.BigIntegerField(null=True, blank=True)
    verification_code = models.CharField(
        max_length=6,
        null=True,
        blank=True,
        help_text="Код для привязки Telegram"
    )
    verified = models.BooleanField(default=False)

    def __str__(self):
        return f"Telegram 2FA для {self.user.username} ({'подтверждено' if self.verified else 'не подтверждено'})"

    class Meta:
        verbose_name = "Устройство Telegram"
        verbose_name_plural = "Устройства Telegram"

    def generate_verification_code(self):
        """Генерация 6-значного кода верификации"""
        self.verification_code = get_random_string(6, '0123456789')
        self.verified = False
        self.save()
        return self.verification_code


class Chats(models.Model):
    chat_photo = models.ImageField(upload_to='chats/', blank=True)
    chat_name = models.CharField(max_length=50, unique=False)
    members = models.ManyToManyField(CustomUser, related_name='chat_rooms')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.chat_name

    def members_count(self):
        return Chats.objects.all.annotate(Count('members'))


class Messages(models.Model):
    room = models.ForeignKey(Chats, on_delete=models.CASCADE, related_name='messages')
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    content = models.TextField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_read = models.BooleanField(default=False)

    class Meta:
        ordering = ['timestamp']

    def __str__(self):
        return f"Message from {self.sender} in {self.room}"


class News(models.Model):
    title = models.CharField(max_length=100)
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    content = models.TextField()
    likes_count = models.IntegerField(default=0)
    dislikes_count = models.IntegerField(default=0)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class NewsImages(models.Model):
    news = models.ForeignKey(News, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to='news/', blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Image for {self.news.title}"

    class Meta:
        ordering = ['created_at']


# class NewsImage(models.Model):
#     news = models.ForeignKey(News, on_delete=models.CASCADE, related_name='images')
#     image = models.ImageField(upload_to='news/')
#     created_at = models.DateTimeField(auto_now_add=True)
#
#     def __str__(self):
#         return f"Image for {self.news.title}"
#
#     class Meta:
#         ordering = ['created_at']


class Comments(models.Model):
    sender = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    new = models.ForeignKey(News, on_delete=models.CASCADE)
    comment = models.TextField()

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now_add=True)


class LikeDislike(models.Model):
    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE)
    post = models.ForeignKey(News, on_delete=models.CASCADE)
    like = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'post')

