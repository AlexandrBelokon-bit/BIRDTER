from django import forms

from config.validators import validate_image_size, validate_video_file

from .models import Post

MAX_POST_MEDIA = 4
MAX_POST_IMAGES = MAX_POST_MEDIA


class MultipleFileInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            return []
        single_image_clean = super().clean
        if isinstance(data, (list, tuple)):
            return [single_image_clean(item, initial) for item in data]
        return [single_image_clean(data, initial)]


class MultipleVideoField(forms.FileField):
    widget = MultipleFileInput

    def clean(self, data, initial=None):
        if not data:
            return []
        single_file_clean = super().clean
        files = data if isinstance(data, (list, tuple)) else [data]
        return [single_file_clean(item, initial) for item in files]


class PostForm(forms.ModelForm):
    images = MultipleImageField(
        label="Изображения",
        required=False,
        validators=(validate_image_size,),
        widget=MultipleFileInput(
            attrs={
                "accept": "image/*",
                "data-media-input": "",
            }
        ),
        help_text="До 4 изображений, каждое не больше 10 МБ.",
    )
    videos = MultipleVideoField(
        label="Видео",
        required=False,
        validators=(validate_video_file,),
        widget=MultipleFileInput(
            attrs={
                "accept": "video/mp4,video/webm,video/quicktime",
                "data-media-input": "",
            }
        ),
        help_text="MP4, WebM или MOV, до 50 МБ каждое.",
    )

    class Meta:
        model = Post
        fields = ("text", "images", "videos")
        widgets = {
            "text": forms.Textarea(
                attrs={
                    "rows": 4,
                    "placeholder": "Что нового? Используйте #хэштеги для трендов",
                    "data-post-input": "",
                }
            ),
        }
        labels = {"text": "Текст публикации"}

    def clean_images(self):
        return self.cleaned_data.get("images", [])

    def clean_videos(self):
        return self.cleaned_data.get("videos", [])

    def clean(self):
        cleaned_data = super().clean()
        delete_ids = self.data.getlist("delete_images") if self.is_bound else []
        delete_video_ids = self.data.getlist("delete_videos") if self.is_bound else []
        existing_count = 0
        if self.instance.pk:
            existing_count = self.instance.images.exclude(pk__in=delete_ids).count()
            existing_count += self.instance.videos.exclude(
                pk__in=delete_video_ids
            ).count()
        images = cleaned_data.get("images", [])
        videos = cleaned_data.get("videos", [])
        if existing_count + len(images) + len(videos) > MAX_POST_MEDIA:
            raise forms.ValidationError(
                f"В публикации может быть не больше {MAX_POST_MEDIA} медиафайлов."
            )
        return cleaned_data

    def selected_images_for_deletion(self):
        if not self.instance.pk:
            return self.instance.images.none()
        return self.instance.images.filter(pk__in=self.data.getlist("delete_images"))

    def selected_videos_for_deletion(self):
        if not self.instance.pk:
            return self.instance.videos.none()
        return self.instance.videos.filter(pk__in=self.data.getlist("delete_videos"))
