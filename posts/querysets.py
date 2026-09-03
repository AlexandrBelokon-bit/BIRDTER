from datetime import timedelta

from django.db.models import Count, Prefetch, Q
from django.utils import timezone

from .models import Hashtag, Reaction


def prepare_posts(queryset, user):
    queryset = (
        queryset.select_related("author")
        .prefetch_related("hashtags", "images", "videos")
        .annotate(
            likes_count=Count(
                "reactions",
                filter=Q(reactions__value=Reaction.Value.LIKE),
                distinct=True,
            ),
            dislikes_count=Count(
                "reactions",
                filter=Q(reactions__value=Reaction.Value.DISLIKE),
                distinct=True,
            ),
            comments_count=Count("comments", distinct=True),
        )
    )
    if user.is_authenticated:
        queryset = queryset.prefetch_related(
            Prefetch(
                "reactions",
                queryset=Reaction.objects.filter(user=user),
                to_attr="viewer_reactions",
            )
        )
    return queryset.order_by("-created_at")


def trending_hashtags(limit=8):
    since = timezone.now() - timedelta(days=7)
    return (
        Hashtag.objects.annotate(
            recent_posts_count=Count(
                "posts",
                filter=Q(posts__created_at__gte=since),
                distinct=True,
            )
        )
        .filter(recent_posts_count__gt=0)
        .order_by("-recent_posts_count", "name")[:limit]
    )
