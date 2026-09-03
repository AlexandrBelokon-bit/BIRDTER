from django.urls import path

from . import views

app_name = "accounts"

urlpatterns = [
    path("register/", views.register, name="register"),
    path("profile/edit/", views.ProfileUpdateView.as_view(), name="profile_edit"),
    path("users/<str:username>/", views.profile_detail, name="profile"),
    path("users/<str:username>/follow/", views.follow_toggle, name="follow_toggle"),
]
