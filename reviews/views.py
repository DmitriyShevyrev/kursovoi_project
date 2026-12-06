import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from catalog.models import Product

from .forms import ReviewForm
from .models import Review

logger = logging.getLogger(__name__)


@login_required(login_url='/login/')
def review_create(request, slug):
    """Приём отзыва с карточки товара.

    Проверку «покупал ли» делаем здесь, а не только в шаблоне: шаблон лишь
    прячет форму, а POST-запрос можно отправить и напрямую.
    """
    product = get_object_or_404(Product, slug=slug)

    if request.method != 'POST':
        return redirect(product.get_absolute_url())

    if not Review.can_user_review(request.user, product):
        logger.warning(
            'Отклонён отзыв: user_id=%s product_id=%s (не покупал или уже оставил)',
            request.user.id, product.id,
        )
        messages.error(
            request,
            'Отзыв можно оставить только на купленный товар, и только один раз.',
        )
        return redirect(product.get_absolute_url())

    form = ReviewForm(request.POST)
    if form.is_valid():
        review = form.save(commit=False)  # объект собран, но в БД ещё не записан
        review.product = product          # товар и автора подставляем сами
        review.user = request.user
        review.save()

        # Текст отзыва в лог не пишем: пользователь может упомянуть в нём
        # своё имя, адрес или телефон. Только идентификаторы и оценку.
        logger.info(
            'Отзыв создан: review_id=%s user_id=%s product_id=%s оценка=%s',
            review.id, request.user.id, product.id, review.rating,
        )
        messages.success(request, 'Спасибо! Ваш отзыв опубликован.')
    else:
        logger.warning(
            'Отзыв не прошёл валидацию: user_id=%s product_id=%s поля=%s',
            request.user.id, product.id, list(form.errors.keys()),
        )
        messages.error(request, 'Не удалось сохранить отзыв, проверьте форму.')

    return redirect(product.get_absolute_url())
