from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from catalog.models import Product


class ReviewQuerySet(models.QuerySet):
    """Свои методы выборки, чтобы не повторять фильтр в каждом представлении."""

    def published(self):
        return self.filter(is_published=True)


class Review(models.Model):
    """Отзыв покупателя о товаре: оценка и текст.

    Оставить отзыв может только тот, кто покупал товар (см. can_user_review).
    Отзыв публикуется сразу, но администратор может скрыть его,
    сняв галочку is_published.
    """

    RATING_CHOICES = [
        (1, '1 — Ужасно'),
        (2, '2 — Плохо'),
        (3, '3 — Нормально'),
        (4, '4 — Хорошо'),
        (5, '5 — Отлично'),
    ]

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Товар',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='reviews',
        verbose_name='Автор',
    )
    rating = models.PositiveSmallIntegerField(
        choices=RATING_CHOICES,
        # choices ограничивают только выпадающий список в формах и админке.
        # Валидаторы проверяют значение и при сохранении из кода — например,
        # когда отзыв придёт через REST API на следующем этапе.
        validators=[MinValueValidator(1), MaxValueValidator(5)],
        verbose_name='Оценка',
    )
    text = models.TextField(verbose_name='Текст отзыва')
    is_published = models.BooleanField(
        default=True,
        verbose_name='Опубликован',
        help_text='Снимите галочку, чтобы скрыть отзыв с сайта.',
    )
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    objects = ReviewQuerySet.as_manager()

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created']
        # Один человек — один отзыв на товар. Иначе рейтинг накручивается
        # повторными отзывами от одного пользователя.
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'user'],
                name='unique_review_per_user_and_product',
            ),
        ]

    def __str__(self):
        return f'Отзыв на {self.product.name} — {self.rating}/5'

    @staticmethod
    def can_user_review(user, product):
        """Может ли пользователь оставить отзыв об этом товаре.

        Условия: авторизован, покупал товар и ещё не оставлял отзыв.

        Отменённые заказы не считаются: иначе можно было бы оформить заказ,
        тут же отменить его и получить право на отзыв.
        """
        if not user.is_authenticated:
            return False

        # У OrderItem.product нет related_name, поэтому обратная связь
        # называется orderitem_set — имя, которое Django строит по умолчанию.
        has_bought = (
            product.orderitem_set
            .filter(order__user=user)
            .exclude(order__status='cancelled')
            .exists()
        )
        if not has_bought:
            return False

        return not Review.objects.filter(product=product, user=user).exists()
