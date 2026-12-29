from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    """Server-validated verified-purchase review form."""

    rating = forms.TypedChoiceField(
        choices=[(i, f'{i} Star{"s" if i > 1 else ""}') for i in range(5, 0, -1)],
        coerce=int,
        widget=forms.Select,
    )

    class Meta:
        model = Review
        fields = ('rating', 'title', 'body')
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'Summarize your experience'}),
            'body': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Share fit, quality, or performance details...'}),
        }
