from django import forms

LANG_CHOICES = [
    ('python', 'Python 3'),
    ('cpp', 'C++'),
    ('c', 'C'),
    ('java', 'Java')
]

class CodeForm(forms.Form):
    language = forms.ChoiceField(choices=LANG_CHOICES, label="Select Language")
    code = forms.CharField(
        widget=forms.Textarea(attrs={'rows': 15, 'cols': 80, 'id': 'code-editor'}),
        label="Enter your code here"
    )
