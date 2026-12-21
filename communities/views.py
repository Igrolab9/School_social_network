from django.shortcuts import render, get_object_or_404, redirect
from django.views import View
from django.contrib import messages
from .models import Community, Post, Membership
from .forms import PostForm


class CommunityDetailView(View):
    """Страница конкретного класса (группы)."""

    def get(self, request, pk):
        community = get_object_or_404(Community, pk=pk)
        posts = Post.objects.filter(community=community).select_related('author').order_by('-created_at')[:20]

        is_member = False
        user_role_in_group = None
        form = PostForm()

        if request.user.is_authenticated:
            membership = community.memberships.filter(user=request.user).first()
            if membership:
                is_member = True
                user_role_in_group = membership.role_in_community

        context = {
            'community': community,
            'posts': posts,
            'is_member': is_member,
            'user_role_in_group': user_role_in_group,
            'form': form
        }
        return render(request, 'communities/community_detail.html', context)

    def post(self, request, pk):
        community = get_object_or_404(Community, pk=pk)

        # Важно: request.FILES должен передаваться обязательно
        form = PostForm(request.POST, request.FILES)

        membership = community.memberships.filter(user=request.user).first()

        if form.is_valid():
            # Проверка прав
            if not membership or membership.role_in_community == Membership.MemberRole.PARENT:
                messages.error(request, "У родителей нет прав на создание постов.")
                return redirect('community_detail', pk=pk)

            try:
                # Создаем объект, но не сохраняем в БД
                post = form.save(commit=False)

                # Явно присваиваем связи
                post.community = community
                post.author = request.user

                # Сохраняем.
                # Мы временно отключили clean() в модели, так что должно сработать.
                post.save()

                messages.success(request, "Пост успешно опубликован!")
                return redirect('community_detail', pk=pk)

            except Exception as e:
                # Если здесь ошибка, мы её поймаем и выведем
                messages.error(request, f"Ошибка при сохранении: {str(e)}")

        else:
            # Если форма не валидна (например, пустое обязательное поле)
            messages.error(request, "Пожалуйста, исправьте ошибки в форме.")

        # Если мы здесь, значит что-то пошло не так (ошибка валидации или except)
        # Перерисовываем страницу

        posts = Post.objects.filter(community=community).select_related('author').order_by('-created_at')[:20]

        context = {
            'community': community,
            'posts': posts,
            'form': form,  # Передаем форму обратно, чтобы сохранить текст и показать ошибки полей
            'is_member': bool(membership),
            'user_role_in_group': membership.role_in_community if membership else None
        }
        return render(request, 'communities/community_detail.html', context)