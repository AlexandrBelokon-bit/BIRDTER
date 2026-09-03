from django.urls import path

from . import views

app_name = "comments"

urlpatterns = [
    path("posts/<int:post_pk>/add/", views.create, name="create"),
    path("<int:pk>/edit/", views.UpdateCommentView.as_view(), name="edit"),
    path("<int:pk>/delete/", views.DeleteCommentView.as_view(), name="delete"),
]
