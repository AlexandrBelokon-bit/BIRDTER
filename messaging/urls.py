from django.urls import path

from . import views

app_name = "messaging"

urlpatterns = [
    path("", views.InboxView.as_view(), name="inbox"),
    path("with/<str:username>/", views.conversation_detail, name="conversation"),
]
