from django.urls import path
from . import views

urlpatterns = [
    # Достижения
    path('my-achievements/', views.AchievementListView.as_view(), name='my_achievements'),
    path('achievements/add/', views.AchievementCreateView.as_view(), name='add_achievement'),

    # Проблемы
    path('report-problem/', views.ProblemReportCreateView.as_view(), name='report_problem'),
    path('my-reports/', views.ProblemReportListView.as_view(), name='my_reports'),

    # Благодарности
    path('gratitude/', views.GratitudeListView.as_view(), name='gratitude_wall'),
    path('gratitude/add/', views.GratitudeCreateView.as_view(), name='add_gratitude'),

    # Жалобы
    path('report/', views.report_content, name='report_content'),
]