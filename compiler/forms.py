from django import forms

LANG_CHOICES = [
    ('python', 'Python 3'),
    ('cpp', 'C++'),
    ('c', 'C'),
    ('java', 'Java')
]

class CodeForm(forms.Form):
    language = forms.ChoiceField(
        choices=LANG_CHOICES,
        label="Select Language"
    )
    code = forms.CharField(
        required=False,  # prevent browser HTML5 validation issues
        widget=forms.Textarea(attrs={
            'rows': 15,
            'cols': 80,
            'id': 'code-editor'
        }),
        label="Enter your code here"
    )

    def clean_code(self):
        """Ensure code is not empty before execution"""
        data = self.cleaned_data['code']
        if not data.strip():
            raise forms.ValidationError("Code cannot be empty.")
        return data

from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django import forms

class SignUpForm(UserCreationForm):
    email = forms.EmailField(required=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password1', 'password2')
