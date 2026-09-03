from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, render
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from accounts.models import User
from comments.forms import CommentForm

from .forms import PostForm
from .models import Hashtag, Post, Reaction
from .querysets import prepare_posts, trending_hashtags
from .services import attach_post_images, attach_post_videos, sync_post_hashtags


class FeedView(ListView):
    model = Post
    template_name = "posts/feed.html"
    context_object_name = "posts"
    paginate_by = 12

    def get_queryset(self):
        queryset = Post.objects.all()
        if self.request.user.is_authenticated:
            following_ids = self.request.user.following_relations.values_list(
                "following_id",
                flat=True,
            )
            if following_ids.exists():
                queryset = queryset.filter(
                    Q(author=self.request.user) | Q(author_id__in=following_ids)
                )
        return prepare_posts(queryset, self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        if self.request.user.is_authenticated:
            context["form"] = PostForm()
        context["page_heading"] = "Главная"
        return context


class ExploreView(ListView):
    model = Post
    template_name = "posts/explore.html"
    context_object_name = "posts"
    paginate_by = 12

    def get_queryset(self):
        return prepare_posts(Post.objects.all(), self.request.user)


class HashtagView(ListView):
    model = Post
    template_name = "posts/hashtag.html"
    context_object_name = "posts"
    paginate_by = 12

    def get_queryset(self):
        self.hashtag = get_object_or_404(Hashtag, name=self.kwargs["name"].casefold())
        return prepare_posts(self.hashtag.posts.all(), self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["hashtag"] = self.hashtag
        return context


class PostDetailView(DetailView):
    model = Post
    template_name = "posts/detail.html"
    context_object_name = "post"

    def get_queryset(self):
        return prepare_posts(Post.objects.all(), self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["comment_form"] = (
            CommentForm() if self.request.user.is_authenticated else None
        )
        context["comments"] = self.object.comments.select_related("author")
        return context


class PostCreateView(LoginRequiredMixin, CreateView):
    model = Post
    form_class = PostForm
    template_name = "posts/form.html"

    def form_valid(self, form):
        form.instance.author = self.request.user
        response = super().form_valid(form)
        sync_post_hashtags(self.object)
        attach_post_images(self.object, form.cleaned_data["images"])
        attach_post_videos(self.object, form.cleaned_data["videos"])
        messages.success(self.request, "Публикация отправлена в ленту.")
        return response


class AuthorRequiredMixin(UserPassesTestMixin):
    raise_exception = True

    def test_func(self):
        return self.get_object().author == self.request.user


class PostUpdateView(LoginRequiredMixin, AuthorRequiredMixin, UpdateView):
    model = Post
    form_class = PostForm
    template_name = "posts/form.html"

    def form_valid(self, form):
        response = super().form_valid(form)
        sync_post_hashtags(self.object)
        form.selected_images_for_deletion().delete()
        form.selected_videos_for_deletion().delete()
        attach_post_images(self.object, form.cleaned_data["images"])
        attach_post_videos(self.object, form.cleaned_data["videos"])
        messages.success(self.request, "Публикация обновлена.")
        return response


class PostDeleteView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Post
    template_name = "posts/confirm_delete.html"
    success_url = reverse_lazy("posts:feed")

    def form_valid(self, form):
        messages.info(self.request, "Публикация удалена.")
        return super().form_valid(form)


@require_POST
@login_required
def react(request, pk, value):
    post = get_object_or_404(Post, pk=pk)
    if value not in Reaction.Value.values:
        return HttpResponseRedirect(post.get_absolute_url())

    reaction = Reaction.objects.filter(user=request.user, post=post).first()
    if reaction and reaction.value == value:
        reaction.delete()
    elif reaction:
        reaction.value = value
        reaction.save(update_fields=("value",))
    else:
        Reaction.objects.create(user=request.user, post=post, value=value)

    redirect_to = request.POST.get("next", "")
    if not url_has_allowed_host_and_scheme(
        redirect_to,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        redirect_to = post.get_absolute_url()
    return HttpResponseRedirect(redirect_to)


def search(request):
    query = request.GET.get("q", "").strip()
    post_queryset = Post.objects.none()
    users = User.objects.none()
    if query:
        post_queryset = prepare_posts(
            Post.objects.filter(text__icontains=query),
            request.user,
        )
        users = User.objects.filter(
            Q(username__icontains=query)
            | Q(display_name__icontains=query)
            | Q(bio__icontains=query)
        ).annotate(posts_count=Count("posts", distinct=True))[:8]

    paginator = Paginator(post_queryset, 12)
    page_obj = paginator.get_page(request.GET.get("page"))
    return render(
        request,
        "posts/search.html",
        {
            "query": query,
            "posts": page_obj.object_list,
            "users": users,
            "page_obj": page_obj,
            "is_paginated": page_obj.has_other_pages(),
        },
    )


def trends(request):
    return render(
        request,
        "posts/trends.html",
        {"trends": trending_hashtags(limit=30)},
    )
