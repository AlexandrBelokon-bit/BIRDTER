import re

from .models import Hashtag, Post, PostImage, PostVideo

HASHTAG_PATTERN = re.compile(r"(?<!\w)#([\w-]{1,64})", re.UNICODE)


def extract_hashtags(text):
    return {match.casefold() for match in HASHTAG_PATTERN.findall(text)}


def sync_post_hashtags(post: Post):
    tags = [
        Hashtag.objects.get_or_create(name=name)[0]
        for name in sorted(extract_hashtags(post.text))
    ]
    post.hashtags.set(tags)


def attach_post_images(post: Post, images):
    last_position = post.media_items[-1].position if post.media_items else -1
    PostImage.objects.bulk_create(
        PostImage(post=post, image=image, position=last_position + 1 + offset)
        for offset, image in enumerate(images)
    )


def attach_post_videos(post: Post, videos):
    last_position = post.media_items[-1].position if post.media_items else -1
    PostVideo.objects.bulk_create(
        PostVideo(post=post, video=video, position=last_position + 1 + offset)
        for offset, video in enumerate(videos)
    )
