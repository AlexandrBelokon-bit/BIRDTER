from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView

from accounts.models import User

from .forms import MessageForm
from .models import Conversation
from .services import (
    create_message,
    get_or_create_direct_conversation,
    mark_conversation_read,
)


class InboxView(LoginRequiredMixin, ListView):
    template_name = "messaging/inbox.html"
    context_object_name = "conversations"

    def get_queryset(self):
        conversations = list(
            Conversation.objects.filter(participants=self.request.user)
            .prefetch_related("participants", "messages")
            .order_by("-updated_at", "-id")
        )
        for conversation in conversations:
            conversation.other_user = next(
                (
                    participant
                    for participant in conversation.participants.all()
                    if participant != self.request.user
                ),
                None,
            )
        return conversations


@login_required
def conversation_detail(request, username):
    target = get_object_or_404(User, username=username)
    if target == request.user:
        messages.info(request, "Нельзя открыть диалог с самим собой.")
        return redirect("messaging:inbox")

    conversation = get_or_create_direct_conversation(request.user, target)
    form = MessageForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        create_message(conversation, request.user, form.cleaned_data["text"])
        return redirect("messaging:conversation", username=target.username)

    mark_conversation_read(conversation, request.user)
    conversation_messages = conversation.messages.select_related("author")
    return render(
        request,
        "messaging/conversation.html",
        {
            "conversation": conversation,
            "conversation_messages": conversation_messages,
            "target_user": target,
            "form": form,
        },
    )
