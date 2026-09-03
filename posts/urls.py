from django.urls import path

from . import views

app_name = "posts"

urlpatterns = [
    path("", views.FeedView.as_view(), name="feed"),
    path("explore/", views.ExploreView.as_view(), name="explore"),
    path("search/", views.search, name="search"),
    path("trends/", views.trends, name="trends"),
    path("tag/<str:name>/", views.HashtagView.as_view(), name="hashtag"),
    path("posts/new/", views.PostCreateView.as_view(), name="create"),
    path("posts/<int:pk>/", views.PostDetailView.as_view(), name="detail"),
    path("posts/<int:pk>/edit/", views.PostUpdateView.as_view(), name="edit"),
    path("posts/<int:pk>/delete/", views.PostDeleteView.as_view(), name="delete"),
    path("posts/<int:pk>/react/<str:value>/", views.react, name="react"),
]
