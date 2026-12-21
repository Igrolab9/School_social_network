from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.conf.urls.static import static
from accounts.views import RegisterView, LoginView, LogoutView # Обновите импорт
from news_feed.views import HomeView
from communities.views import CommunityDetailView # Импорт
from communities.views import CommunityDetailView, AddCommentView, ToggleLikeView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', HomeView.as_view(), name='home'),
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),     # <-- Добавили
    path('logout/', LogoutView.as_view(), name='logout'),  # <-- Добавили
    path('class/<int:pk>/', CommunityDetailView.as_view(), name='community_detail'),
    path('class/<int:pk>/comment/<int:post_id>/', AddCommentView.as_view(), name='add_comment'),
    path('class/<int:pk>/like/<int:post_id>/', ToggleLikeView.as_view(), name='toggle_like'),
]

# Раздача медиафайлов в режиме DEBUG
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)