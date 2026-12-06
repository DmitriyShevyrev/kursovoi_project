from django import forms

from .models import Review


class ReviewForm(forms.ModelForm):
    """Форма отзыва. Товар и автор берутся не из формы, а из запроса —
    иначе пользователь мог бы подменить их в HTML и написать отзыв от чужого
    имени или о другом товаре."""

    class Meta:
        model = Review
        fields = ['rating', 'text']
        widgets = {
            'rating': forms.Select(attrs={'class': 'form-select'}),
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 4,
                'placeholder': 'Расскажите, понравился ли товар',
            }),
        }
        labels = {
            'rating': 'Оценка',
            'text': 'Ваш отзыв',
        }
