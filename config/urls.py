from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from accounts.views import RegisterView, LoginView, LogoutView
from news_feed.views import HomeView
from communities.views import CommunityDetailView, AddCommentView, ToggleLikeView
from messaging.views import InboxView, NewMessageView, ChatRoomView, MessageAttachmentView
from news_feed.views import HomeView, HistoryView, scan_quest_code

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),

    # Профиль пользователя
    path('accounts/', include('accounts.urls')),

    # Классы и посты
    path('class/<int:pk>/', CommunityDetailView.as_view(), name='community_detail'),
    path('class/<int:pk>/comment/<int:post_id>/', AddCommentView.as_view(), name='add_comment'),
    path('class/<int:pk>/like/<int:post_id>/', ToggleLikeView.as_view(), name='toggle_like'),

    # Сообщения
    path('messages/', InboxView.as_view(), name='inbox'),
    path('messages/new/', NewMessageView.as_view(), name='new_message'),
    path('messages/chat/<int:conv_id>/', ChatRoomView.as_view(), name='chat_room'),
    path('messages/attachment/<int:message_id>/', MessageAttachmentView.as_view(), name='message_attachment'),

    path('', include('achievements.urls')),

    path('', HomeView.as_view(), name='home'),
    path('history/', HistoryView.as_view(), name='history'),
    path('quest/scan/', scan_quest_code, name='scan_quest'),
]

# Раздача медиафайлов в режиме DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)