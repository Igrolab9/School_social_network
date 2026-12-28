from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import RegisterView, LoginView, LogoutView
from news_feed.views import HomeView
from communities.views import CommunityDetailView, AddCommentView, ToggleLikeView
from messaging.views import InboxView, NewMessageView, ChatRoomView, MessageAttachmentView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('logout/', LogoutView.as_view(), name='logout'),
    path('class/<int:pk>/', CommunityDetailView.as_view(), name='community_detail'),
    path('class/<int:pk>/comment/<int:post_id>/', AddCommentView.as_view(), name='add_comment'),
    path('class/<int:pk>/like/<int:post_id>/', ToggleLikeView.as_view(), name='toggle_like'),
    path('messages/', InboxView.as_view(), name='inbox'),
    path('messages/new/', NewMessageView.as_view(), name='new_message'),
    path('messages/chat/<int:conv_id>/', ChatRoomView.as_view(), name='chat_room'),
    # Вложения скачиваются ТОЛЬКО через эту view с проверкой прав доступа
    path('messages/attachment/<int:message_id>/', MessageAttachmentView.as_view(), name='message_attachment'),
]

# Раздача медиафайлов в режиме DEBUG.
# ВНИМАНИЕ: вложений сообщений здесь нет — они лежат в приватном
# хранилище PRIVATE_MEDIA_ROOT и раздаются через MessageAttachmentView.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
