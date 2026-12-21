from django import forms
from .models import Post

class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ['content', 'image']
        widgets = {
            'content': forms.Textarea(attrs={
                'class': 'form-control',
                'placeholder': 'Что нового в классе?',
                'rows': 3,
                'style': 'width: 100%; padding: 10px; border: 1px solid #ddd; border-radius: 4px; resize: vertical;'
            }),
            'image': forms.ClearableFileInput(attrs={
                'class': 'form-control-file',
                'style': 'margin-top: 10px;'
            })
        }