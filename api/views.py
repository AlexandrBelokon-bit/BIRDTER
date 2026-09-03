from django.db.models import BooleanField, Count, Exists, OuterRef, Q, Value
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import filters, generics, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response

from accounts.models import Follow, User
from comments.models import Comment
from messaging.models import Conversation
from messaging.services import (
    create_message,
    direct_key_for,
    get_or_create_direct_conversation,
)
from posts.models import Hashtag, Post, Reaction
from posts.querysets import prepare_posts

from .permissions import IsAuthorOrReadOnly
from .serializers import (
    CommentSerializer,
    ConversationSerializer,
    CurrentUserSerializer,
    HashtagSerializer,
    MessageSerializer,
    PostSerializer,
    ReactionInputSerializer,
    RegistrationSerializer,
    UserSerializer,
)


class RegistrationView(generics.CreateAPIView):
    queryset = User.objects.all()
    serializer_class = RegistrationSerializer


class CommentViewSet(viewsets.ModelViewSet):
    serializer_class = CommentSerializer
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly)
    filter_backends = (filters.OrderingFilter,)
    ordering_fields = ("created_at", "updated_at")
    ordering = ("created_at", "id")

    def get_queryset(self):
        queryset = Comment.objects.select_related("author", "post")
        post_id = self.request.query_params.get("post")
        if post_id:
            queryset = queryset.filter(post_id=post_id)
        return queryset

    def perform_create(self, serializer):
        post_id = self.request.data.get("post")
        if not post_id:
            raise serializers.ValidationError({"post": "Укажите публикацию."})
        post = get_object_or_404(Post, pk=post_id)
        serializer.save(post=post, author=self.request.user)


class ConversationViewSet(viewsets.ViewSet):
    serializer_class = ConversationSerializer
    queryset = Conversation.objects.all()
    lookup_value_regex = r"\d+"
    permission_classes = (IsAuthenticated,)

    def _get_conversation(self, pk, user):
        return get_object_or_404(
            Conversation.objects.prefetch_related("participants"),
            pk=pk,
            participants=user,
        )

    def list(self, request):
        queryset = (
            Conversation.objects.filter(participants=request.user)
            .prefetch_related("participants")
            .order_by("-updated_at", "-id")
        )
        return Response(ConversationSerializer(queryset, many=True).data)

    def retrieve(self, request, pk=None):
        conversation = self._get_conversation(pk, request.user)
        return Response(ConversationSerializer(conversation).data)

    def create(self, request):
        username = str(request.data.get("username", "")).strip()
        target = get_object_or_404(User, username=username)
        if target == request.user:
            return Response(
                {"detail": "Нельзя создать диалог с самим собой."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        conversation, created = self._get_or_create_conversation(request.user, target)
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(
            ConversationSerializer(conversation).data, status=response_status
        )

    @staticmethod
    def _get_or_create_conversation(first_user, second_user):
        existed = Conversation.objects.filter(
            direct_key=direct_key_for(first_user, second_user)
        ).exists()
        conversation = get_or_create_direct_conversation(first_user, second_user)
        return conversation, not existed

    @action(detail=True, methods=("get", "post"), url_path="messages")
    def messages(self, request, pk=None):
        conversation = self._get_conversation(pk, request.user)
        if request.method == "GET":
            queryset = conversation.messages.select_related("author")
            return Response(MessageSerializer(queryset, many=True).data)

        serializer = MessageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        message = create_message(
            conversation, request.user, serializer.validated_data["text"]
        )
        return Response(MessageSerializer(message).data, status=status.HTTP_201_CREATED)


class UserViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = UserSerializer
    parser_classes = (JSONParser, FormParser, MultiPartParser)
    lookup_field = "username"
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("username", "display_name", "bio")
    ordering_fields = ("username", "date_joined", "posts_count", "followers_count")
    ordering = ("username",)

    def get_queryset(self):
        queryset = User.objects.annotate(
            posts_count=Count("posts", distinct=True),
            followers_count=Count("follower_relations", distinct=True),
            following_count=Count("following_relations", distinct=True),
        )
        if self.request.user.is_authenticated:
            queryset = queryset.annotate(
                is_following=Exists(
                    Follow.objects.filter(
                        follower=self.request.user,
                        following=OuterRef("pk"),
                    )
                )
            )
        else:
            queryset = queryset.annotate(
                is_following=Value(False, output_field=BooleanField())
            )
        return queryset

    def get_serializer_class(self):
        if self.action == "me":
            return CurrentUserSerializer
        return super().get_serializer_class()

    @extend_schema(responses=CurrentUserSerializer)
    @action(
        detail=False, methods=("get", "patch"), permission_classes=(IsAuthenticated,)
    )
    def me(self, request):
        if request.method == "PATCH":
            serializer = self.get_serializer(
                request.user,
                data=request.data,
                partial=True,
            )
            serializer.is_valid(raise_exception=True)
            serializer.save()
        else:
            serializer = self.get_serializer(request.user)
        return Response(serializer.data)

    @extend_schema(request=None, responses=UserSerializer)
    @action(
        detail=True,
        methods=("post", "delete"),
        permission_classes=(IsAuthenticated,),
    )
    def follow(self, request, username=None):
        target = self.get_object()
        if target == request.user:
            return Response(
                {"detail": "Нельзя подписаться на самого себя."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if request.method == "DELETE":
            Follow.objects.filter(
                follower=request.user,
                following=target,
            ).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        _, created = Follow.objects.get_or_create(
            follower=request.user,
            following=target,
        )
        response_status = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        target = self.get_queryset().get(pk=target.pk)
        return Response(self.get_serializer(target).data, status=response_status)


class PostViewSet(viewsets.ModelViewSet):
    serializer_class = PostSerializer
    parser_classes = (JSONParser, FormParser, MultiPartParser)
    permission_classes = (IsAuthenticatedOrReadOnly, IsAuthorOrReadOnly)
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = (
        "text",
        "author__username",
        "author__display_name",
        "hashtags__name",
    )
    ordering_fields = ("created_at", "updated_at", "likes_count")
    ordering = ("-created_at",)

    def get_queryset(self):
        queryset = Post.objects.all()
        author = self.request.query_params.get("author")
        hashtag = self.request.query_params.get("hashtag")
        if author:
            queryset = queryset.filter(author__username=author)
        if hashtag:
            queryset = queryset.filter(hashtags__name=hashtag.casefold())
        return prepare_posts(queryset, self.request.user)

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)

    @action(detail=False, methods=("get",), permission_classes=(IsAuthenticated,))
    def feed(self, request):
        following_ids = request.user.following_relations.values_list(
            "following_id",
            flat=True,
        )
        queryset = Post.objects.filter(
            Q(author=request.user) | Q(author_id__in=following_ids)
        )
        queryset = self.filter_queryset(prepare_posts(queryset, request.user))
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
        return Response(self.get_serializer(queryset, many=True).data)

    @extend_schema(
        request=ReactionInputSerializer,
        responses={200: PostSerializer, 204: None},
    )
    @action(
        detail=True,
        methods=("post", "delete"),
        permission_classes=(IsAuthenticated,),
    )
    def reaction(self, request, pk=None):
        post = self.get_object()
        if request.method == "DELETE":
            Reaction.objects.filter(user=request.user, post=post).delete()
            return Response(status=status.HTTP_204_NO_CONTENT)

        serializer = ReactionInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        Reaction.objects.update_or_create(
            user=request.user,
            post=post,
            defaults={"value": serializer.validated_data["value"]},
        )
        post = prepare_posts(Post.objects.filter(pk=post.pk), request.user).get()
        return Response(self.get_serializer(post).data)

    @extend_schema(request=None, responses={204: None})
    @action(
        detail=True,
        methods=("delete",),
        url_path=r"images/(?P<image_id>\d+)",
        permission_classes=(IsAuthenticated, IsAuthorOrReadOnly),
    )
    def image(self, request, pk=None, image_id=None):
        post = self.get_object()
        image = get_object_or_404(post.images, pk=image_id)
        image.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(request=None, responses={204: None})
    @action(
        detail=True,
        methods=("delete",),
        url_path=r"videos/(?P<video_id>\d+)",
        permission_classes=(IsAuthenticated, IsAuthorOrReadOnly),
    )
    def video(self, request, pk=None, video_id=None):
        post = self.get_object()
        video = get_object_or_404(post.videos, pk=video_id)
        video.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class HashtagViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HashtagSerializer
    lookup_field = "name"
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ("name",)
    ordering_fields = ("name", "posts_count")
    ordering = ("-posts_count", "name")

    def get_queryset(self):
        return Hashtag.objects.annotate(posts_count=Count("posts", distinct=True))
