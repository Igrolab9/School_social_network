from django.shortcuts import render
from django.views import View
from .models import NewsPost


class HomeView(View):
    """Главная страница с общей лентой новостей школы."""

    def get(self, request):
        # Получаем последние 10 новостей
        news = NewsPost.objects.all()[:10]
        return render(request, 'news_feed/home.html', {'news_list': news})