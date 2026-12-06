from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.test import TestCase

from catalog.models import Category, Product
from orders.models import Order, OrderItem

from .models import Review


class ReviewTestBase(TestCase):
    """Общая заготовка: товар, покупатель с заказом и посторонний пользователь."""

    def setUp(self):
        category = Category.objects.create(name='Тест', slug='test')
        self.product = Product.objects.create(
            name='Товар', slug='tovar',
            category=category, price=500, available=True,
        )

        # Покупатель: есть заказ с этим товаром
        self.buyer = User.objects.create_user(username='buyer', password='TestPass123!')
        self.order = Order.objects.create(
            user=self.buyer,
            first_name='Иван', last_name='Иванов',
            address='ул. Ленина, 1', status='completed',
        )
        OrderItem.objects.create(
            order=self.order, product=self.product, price=500, quantity=1,
        )

        # Посторонний: ничего не покупал
        self.stranger = User.objects.create_user(username='stranger', password='TestPass123!')

    def post_review(self, rating=5, text='Отличный товар'):
        return self.client.post(
            f'/product/{self.product.slug}/review/',
            {'rating': rating, 'text': text},
        )


class ReviewPermissionTests(ReviewTestBase):
    """Отзыв может оставить только покупатель, и только один раз."""

    def test_buyer_can_leave_review(self):
        self.client.login(username='buyer', password='TestPass123!')
        response = self.post_review(rating=5, text='Отличный товар')

        self.assertRedirects(response, self.product.get_absolute_url())
        review = Review.objects.get(product=self.product, user=self.buyer)
        self.assertEqual(review.rating, 5)
        self.assertTrue(review.is_published)

    def test_stranger_cannot_leave_review(self):
        # Товар не покупал — отзыв не должен появиться.
        # assertLogs заодно перехватывает предупреждение, чтобы оно
        # не засоряло вывод тестов, и проверяет, что оно вообще пишется.
        self.client.login(username='stranger', password='TestPass123!')
        with self.assertLogs('reviews', level='WARNING') as cm:
            self.post_review()

        self.assertEqual(Review.objects.count(), 0)
        self.assertIn('Отклонён отзыв', '\n'.join(cm.output))

    def test_cancelled_order_does_not_grant_right_to_review(self):
        # Иначе можно было бы заказать, отменить и написать отзыв.
        self.order.status = 'cancelled'
        self.order.save()

        self.client.login(username='buyer', password='TestPass123!')
        with self.assertLogs('reviews', level='WARNING'):
            self.post_review()

        self.assertEqual(Review.objects.count(), 0)

    def test_second_review_is_rejected(self):
        self.client.login(username='buyer', password='TestPass123!')
        self.post_review(rating=5, text='Первый отзыв')

        with self.assertLogs('reviews', level='WARNING'):
            self.post_review(rating=1, text='Второй отзыв')

        self.assertEqual(Review.objects.count(), 1)
        self.assertEqual(Review.objects.first().rating, 5)  # остался первый

    def test_anonymous_is_redirected_to_login(self):
        response = self.post_review()
        self.assertEqual(Review.objects.count(), 0)
        self.assertIn('/login/', response['Location'])

    def test_database_forbids_duplicate_review(self):
        """Запрет дублей закреплён и на уровне БД, а не только во вьюхе."""
        Review.objects.create(product=self.product, user=self.buyer, rating=5, text='Раз')
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Review.objects.create(
                    product=self.product, user=self.buyer, rating=1, text='Два',
                )


class ReviewRatingTests(ReviewTestBase):
    """Средняя оценка и видимость отзывов."""

    def test_average_rating_is_none_without_reviews(self):
        self.assertIsNone(self.product.average_rating())
        self.assertEqual(self.product.reviews_count(), 0)

    def test_average_rating_counts_only_published(self):
        Review.objects.create(product=self.product, user=self.buyer, rating=5, text='Хорошо')
        Review.objects.create(
            product=self.product, user=self.stranger, rating=1, text='Плохо',
            is_published=False,  # скрыт администратором
        )

        # Учитывается только опубликованный отзыв: (5) / 1 = 5.0
        self.assertEqual(self.product.average_rating(), 5.0)
        self.assertEqual(self.product.reviews_count(), 1)

    def test_average_rating_is_rounded(self):
        Review.objects.create(product=self.product, user=self.buyer, rating=5, text='Раз')
        Review.objects.create(product=self.product, user=self.stranger, rating=4, text='Два')
        third = User.objects.create_user(username='third', password='TestPass123!')
        Review.objects.create(product=self.product, user=third, rating=4, text='Три')

        # (5 + 4 + 4) / 3 = 4.333... → 4.3
        self.assertEqual(self.product.average_rating(), 4.3)

    def test_hidden_review_not_shown_on_page(self):
        Review.objects.create(
            product=self.product, user=self.buyer, rating=1,
            text='Скрытый текст отзыва', is_published=False,
        )
        response = self.client.get(self.product.get_absolute_url())
        self.assertNotContains(response, 'Скрытый текст отзыва')

    def test_published_review_is_shown_on_page(self):
        Review.objects.create(
            product=self.product, user=self.buyer, rating=4, text='Видимый отзыв',
        )
        response = self.client.get(self.product.get_absolute_url())
        self.assertContains(response, 'Видимый отзыв')


class ReviewLoggingTests(ReviewTestBase):
    """Текст отзыва не должен попадать в лог: в нём бывают ПДн."""

    def test_review_log_has_ids_but_no_text(self):
        self.client.login(username='buyer', password='TestPass123!')

        with self.assertLogs('reviews', level='INFO') as cm:
            self.post_review(
                rating=5,
                text='Звоните мне, Пётр Незабудкин, тел. +7 900 123-45-67',
            )

        log = '\n'.join(cm.output)
        review = Review.objects.get()

        self.assertIn(f'review_id={review.id}', log)
        self.assertIn(f'user_id={self.buyer.id}', log)
        self.assertIn('оценка=5', log)

        for personal in ('Незабудкин', 'Пётр', '900', 'Звоните'):
            self.assertNotIn(personal, log)
