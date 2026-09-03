from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import User


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="Электронная почта")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "display_name", "email")
        labels = {
            "username": "Имя пользователя",
            "display_name": "Отображаемое имя",
        }


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ("avatar", "display_name", "bio", "website", "email")
        widgets = {
            "avatar": forms.ClearableFileInput(attrs={"accept": "image/*"}),
            "bio": forms.Textarea(attrs={"rows": 4}),
        }
