"""
URL configuration for src project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""


from django.contrib import admin
from django.urls import path, include

from authenticate.urls import url_tokens, url_auth
from map import views
from django.conf import settings
from django.conf.urls.static import static

from map.urls import url_options, url_friends, url_profile,\
    url_chats, url_comments, url_likes,\
    url_api, url_news


urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.MainView.as_view(), name='index'),
    path('options/', views.options_view, name='options'),
    path('api/token/', include(url_tokens)),
    path('', include(url_auth)),
    path('', include(url_likes)),
    path('friends/', include(url_friends)),
    path('profile/', include(url_profile)),
    path('chats/', include(url_chats)),
    path('options/', include(url_options)),
    path('comments/', include(url_comments)),
    path('', include(url_api)),
    path('', include(url_news)),
]

if settings.DEBUG:
    # import debug_toolbar
    # urlpatterns = [
    #     path('__debug__/', include(debug_toolbar.urls))
    # ] + urlpatterns

    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
