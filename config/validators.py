from pathlib import Path

from django.core.exceptions import ValidationError

MAX_IMAGE_SIZE = 10 * 1024 * 1024
MAX_VIDEO_SIZE = 50 * 1024 * 1024
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".webm", ".mov"}
ALLOWED_VIDEO_CONTENT_TYPES = {"video/mp4", "video/webm", "video/quicktime"}


def validate_image_size(image):
    if image.size > MAX_IMAGE_SIZE:
        raise ValidationError("Размер изображения не должен превышать 10 МБ.")


def validate_video_file(video):
    if video.size > MAX_VIDEO_SIZE:
        raise ValidationError("Размер видео не должен превышать 50 МБ.")

    extension = Path(video.name).suffix.casefold()
    content_type = getattr(video, "content_type", "")
    if extension not in ALLOWED_VIDEO_EXTENSIONS:
        raise ValidationError("Поддерживаются видео в форматах MP4, WebM и MOV.")
    if content_type and content_type not in ALLOWED_VIDEO_CONTENT_TYPES:
        raise ValidationError("Файл не похож на поддерживаемое видео.")
