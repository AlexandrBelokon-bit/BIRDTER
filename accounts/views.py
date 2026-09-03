from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import UpdateView

from posts.querysets import prepare_posts

from .forms import ProfileForm, RegistrationForm
from .models import Follow, User


def register(request):
    if request.user.is_authenticated:
        return redirect("posts:feed")

    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(request, "Профиль создан. Добро пожаловать в BIRDTER!")
        return redirect("posts:feed")
    return render(request, "accounts/register.html", {"form": form})


def profile_detail(request, username):
    profile_user = get_object_or_404(
        User.objects.annotate(
            followers_count=Count("follower_relations", distinct=True),
            following_count=Count("following_relations", distinct=True),
        ),
        username=username,
    )
    posts = prepare_posts(profile_user.posts.all(), request.user)
    is_following = False
    if request.user.is_authenticated and request.user != profile_user:
        is_following = Follow.objects.filter(
            follower=request.user,
            following=profile_user,
        ).exists()
    return render(
        request,
        "accounts/profile.html",
        {
            "profile_user": profile_user,
            "posts": posts,
            "is_following": is_following,
        },
    )


class ProfileUpdateView(LoginRequiredMixin, UpdateView):
    model = User
    form_class = ProfileForm
    template_name = "accounts/profile_form.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_success_url(self):
        messages.success(self.request, "Изменения профиля сохранены.")
        return reverse_lazy(
            "accounts:profile",
            kwargs={"username": self.request.user.username},
        )


@require_POST
@login_required
def follow_toggle(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        return HttpResponseBadRequest("Нельзя подписаться на самого себя.")

    relation, created = Follow.objects.get_or_create(
        follower=request.user,
        following=target,
    )
    if created:
        messages.success(request, f"Вы подписались на @{target.username}.")
    else:
        relation.delete()
        messages.info(request, f"Вы отписались от @{target.username}.")
    return redirect("accounts:profile", username=target.username)
