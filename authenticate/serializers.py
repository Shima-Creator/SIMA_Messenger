from rest_framework import serializers
from authenticate.models import News


class NewsSerializer(serializers.ModelSerializer):
    class Meta:
        model = News
        fields = ['id', 'title', 'sender',
                  'pic_new', 'content', 'likes_count',
                  'dislikes_count', 'created_at', 'updated_at']


