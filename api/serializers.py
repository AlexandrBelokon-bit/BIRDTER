from rest_framework import serializers

from accounts.models import User
from comments.models import Comment
from config.validators import validate_image_size, validate_video_file
from messaging.models import Conversation, Message
from posts.forms import MAX_POST_IMAGES
from posts.models import Hashtag, Post, PostImage, PostVideo, Reaction
from posts.services import attach_post_images, attach_post_videos, sync_post_hashtags


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)
    password_confirm = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = (
            "username",
            "display_name",
            "email",
            "password",
            "password_confirm",
        )

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError(
                {"password_confirm": "Пароли не совпадают."}
            )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserBriefSerializer(serializers.ModelSerializer):
    public_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ("username", "public_name", "avatar")
        read_only_fields = fields


class UserSerializer(serializers.ModelSerializer):
    public_name = serializers.CharField(read_only=True)
    posts_count = serializers.IntegerField(read_only=True, default=0)
    followers_count = serializers.IntegerField(read_only=True, default=0)
    following_count = serializers.IntegerField(read_only=True, default=0)
    is_following = serializers.BooleanField(read_only=True, default=False)

    class Meta:
        model = User
        fields = (
            "username",
            "public_name",
            "display_name",
            "bio",
            "website",
            "avatar",
            "date_joined",
            "posts_count",
            "followers_count",
            "following_count",
            "is_following",
        )
        read_only_fields = fields


class CurrentUserSerializer(serializers.ModelSerializer):
    public_name = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = (
            "username",
            "public_name",
            "display_name",
            "bio",
            "website",
            "email",
            "avatar",
        )
        read_only_fields = ("username", "public_name")


class HashtagSerializer(serializers.ModelSerializer):
    posts_count = serializers.IntegerField(read_only=True, default=0)

    class Meta:
        model = Hashtag
        fields = ("name", "posts_count")
        read_only_fields = fields


class CommentSerializer(serializers.ModelSerializer):
    author = UserBriefSerializer(read_only=True)
    post = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = ("id", "post", "author", "text", "created_at", "updated_at")
        read_only_fields = ("id", "post", "author", "created_at", "updated_at")

    def validate_text(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Комментарий не может быть пустым.")
        return value


class MessageSerializer(serializers.ModelSerializer):
    author = UserBriefSerializer(read_only=True)
    conversation = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = Message
        fields = (
            "id",
            "conversation",
            "author",
            "text",
            "created_at",
            "updated_at",
            "is_deleted",
        )
        read_only_fields = (
            "id",
            "conversation",
            "author",
            "created_at",
            "updated_at",
            "is_deleted",
        )

    def validate_text(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Сообщение не может быть пустым.")
        return value


class ConversationSerializer(serializers.ModelSerializer):
    participants = UserBriefSerializer(many=True, read_only=True)
    last_message = serializers.SerializerMethodField()

    class Meta:
        model = Conversation
        fields = ("id", "participants", "last_message", "created_at", "updated_at")
        read_only_fields = fields

    def get_last_message(self, obj) -> dict | None:
        message = (
            obj.messages.select_related("author").order_by("-created_at", "-id").first()
        )
        return MessageSerializer(message).data if message else None


class PostImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostImage
        fields = ("id", "image", "position")
        read_only_fields = fields


class PostVideoSerializer(serializers.ModelSerializer):
    class Meta:
        model = PostVideo
        fields = ("id", "video", "position", "mime_type")
        read_only_fields = fields


class PostSerializer(serializers.ModelSerializer):
    author = UserBriefSerializer(read_only=True)
    hashtags = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="name",
    )
    likes_count = serializers.IntegerField(read_only=True, default=0)
    dislikes_count = serializers.IntegerField(read_only=True, default=0)
    comments_count = serializers.IntegerField(read_only=True, default=0)
    viewer_reaction = serializers.CharField(read_only=True, allow_null=True)
    images = PostImageSerializer(many=True, read_only=True)
    videos = PostVideoSerializer(many=True, read_only=True)
    uploaded_images = serializers.ListField(
        child=serializers.ImageField(
            max_length=None,
            use_url=False,
            validators=(validate_image_size,),
        ),
        write_only=True,
        required=False,
        max_length=MAX_POST_IMAGES,
    )
    uploaded_videos = serializers.ListField(
        child=serializers.FileField(
            max_length=None,
            use_url=False,
            validators=(validate_video_file,),
        ),
        write_only=True,
        required=False,
        max_length=MAX_POST_IMAGES,
    )

    class Meta:
        model = Post
        fields = (
            "id",
            "author",
            "text",
            "hashtags",
            "likes_count",
            "dislikes_count",
            "comments_count",
            "viewer_reaction",
            "images",
            "videos",
            "uploaded_images",
            "uploaded_videos",
            "created_at",
            "updated_at",
        )
        read_only_fields = (
            "id",
            "author",
            "hashtags",
            "likes_count",
            "dislikes_count",
            "comments_count",
            "viewer_reaction",
            "images",
            "videos",
            "created_at",
            "updated_at",
        )

    def validate_text(self, value):
        if not value.strip():
            raise serializers.ValidationError("Публикация не может быть пустой.")
        return value

    def validate(self, attrs):
        uploaded_images = attrs.get("uploaded_images", [])
        uploaded_videos = attrs.get("uploaded_videos", [])
        existing_count = 0
        if self.instance:
            existing_count = self.instance.images.count() + self.instance.videos.count()
        if (
            existing_count + len(uploaded_images) + len(uploaded_videos)
            > MAX_POST_IMAGES
        ):
            raise serializers.ValidationError(
                {
                    "uploaded_images": (
                        f"В публикации может быть не больше {MAX_POST_IMAGES} "
                        "медиафайлов."
                    )
                }
            )
        return attrs

    def create(self, validated_data):
        uploaded_images = validated_data.pop("uploaded_images", [])
        uploaded_videos = validated_data.pop("uploaded_videos", [])
        post = super().create(validated_data)
        sync_post_hashtags(post)
        attach_post_images(post, uploaded_images)
        attach_post_videos(post, uploaded_videos)
        return post

    def update(self, instance, validated_data):
        uploaded_images = validated_data.pop("uploaded_images", [])
        uploaded_videos = validated_data.pop("uploaded_videos", [])
        post = super().update(instance, validated_data)
        sync_post_hashtags(post)
        attach_post_images(post, uploaded_images)
        attach_post_videos(post, uploaded_videos)
        return post


class ReactionInputSerializer(serializers.Serializer):
    value = serializers.ChoiceField(choices=Reaction.Value.choices)
