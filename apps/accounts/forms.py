"""
Форми реєстрації та входу для кастомного User.

UserCreationForm — стандартна Django-форма з двома полями пароля (password + password confirmation),
вона вже робить валідацію збігу та виклик AUTH_PASSWORD_VALIDATORS. Ми тільки кажемо їй,
з якою моделлю працювати та які поля виводити.
"""

from __future__ import annotations

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class RegistrationForm(UserCreationForm):
    """Форма реєстрації: email + ім'я/прізвище + пароль (двічі)."""

    class Meta(UserCreationForm.Meta):
        # Кажемо формі: модель саме наша, а не дефолтна Django auth.User
        model = User
        # email — основне поле (логін); first_name/last_name необов'язкові,
        # але одразу збираємо, щоб не змушувати юзера лізти у профіль після реєстрації.
        # password1/password2 додає сам UserCreationForm — їх явно не вказуємо.
        fields = ("email", "first_name", "last_name", "phone", "date_of_birth")

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # Bootstrap 5 використовує клас form-control. Простіше додати програмно в одному місці,
        # ніж писати widget=forms.TextInput(attrs={...}) на кожне поле.
        for field in self.fields.values():
            existing_classes = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (existing_classes + " form-control").strip()

        # Підказка date_of_birth — нативний date-picker браузера
        self.fields["date_of_birth"].widget = forms.DateInput(
            attrs={"type": "date", "class": "form-control"}
        )


class EmailAuthenticationForm(AuthenticationForm):
    """Форма входу: перейменовуємо поле 'username' на 'email' у відображенні.

    Django використовує USERNAME_FIELD під капотом, тому ім'я поля у формі
    змінювати не потрібно — лише підпис (label) і CSS-клас.
    """

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        # Поле 'username' насправді приймає email (бо USERNAME_FIELD='email')
        self.fields["username"].label = "Email"
        self.fields["username"].widget.attrs.update(
            {"class": "form-control", "autofocus": True, "type": "email"}
        )
        self.fields["password"].widget.attrs.update({"class": "form-control"})
