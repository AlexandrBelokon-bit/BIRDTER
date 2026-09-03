from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django.views.generic import DeleteView, UpdateView

from posts.models import Post
from posts.querysets import prepare_posts

from .forms import CommentForm
from .models import Comment


def _detail_context(request, post, form=None):
    prepared_post = prepare_posts(
        Post.objects.filter(pk=post.pk),
        request.user,
    ).get()
    return {
        "post": prepared_post,
        "comment_form": form or CommentForm(),
    }


@require_POST
@login_required
def create(request, post_pk):
    post = get_object_or_404(Post, pk=post_pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        messages.success(request, "Комментарий добавлен.")
        return redirect(post.get_absolute_url())
    return render(request, "posts/detail.html", _detail_context(request, post, form))


class AuthorRequiredMixin(UserPassesTestMixin):
    raise_exception = True

    def test_func(self):
        return self.get_object().author == self.request.user


class UpdateCommentView(LoginRequiredMixin, AuthorRequiredMixin, UpdateView):
    model = Comment
    form_class = CommentForm
    template_name = "comments/form.html"
    context_object_name = "comment"

    def get_success_url(self):
        return self.object.post.get_absolute_url()

    def form_valid(self, form):
        messages.success(self.request, "Комментарий обновлён.")
        return super().form_valid(form)


class DeleteCommentView(LoginRequiredMixin, AuthorRequiredMixin, DeleteView):
    model = Comment
    template_name = "comments/confirm_delete.html"
    context_object_name = "comment"

    def get_success_url(self):
        return self.object.post.get_absolute_url()

    def form_valid(self, form):
        messages.info(self.request, "Комментарий удалён.")
        return super().form_valid(form)
