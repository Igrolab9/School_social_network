from django.urls import path
from .views import ProfileView, ProfileEditView

urlpatterns = [
    path('profile/<int:pk>/', ProfileView.as_view(), name='profile'),
    path('my-profile/', ProfileView.as_view(), name='my_profile'),
    path('my-profile/edit/', ProfileEditView.as_view(), name='profile_edit'),
]