from django.db.models.signals import post_delete
from django.dispatch import receiver

from .models import PostImage, PostVideo


@receiver(post_delete, sender=PostImage)
def delete_post_image_file(sender, instance, **kwargs):
    if instance.image:
        instance.image.delete(save=False)


@receiver(post_delete, sender=PostVideo)
def delete_post_video_file(sender, instance, **kwargs):
    if instance.video:
        instance.video.delete(save=False)
