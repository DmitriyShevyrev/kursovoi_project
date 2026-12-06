from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase

from cart.models import Cart, CartItem
from catalog.models import Category, Product
from orders.models import Order, OrderItem
from reviews.models import Review
from users.models import Profile


class SeedDataTests(TestCase):
    def test_seed_is_additive_and_repeatable(self):
        user_model = get_user_model()
        original = user_model.objects.create_user(username="original")
        category = Category.objects.create(name="Тест", slug="test")
        for i in range(2):
            Product.objects.create(name=f"Товар {i}", slug=f"item-{i}",
                                   category=category, price=100, available=True)
        for _ in range(2):
            call_command("seed_data", stdout=StringIO())
            self.assertEqual(user_model.objects.count(), 101)
            self.assertEqual(Profile.objects.count(), 101)
            self.assertEqual(Cart.objects.count(), 100)
            self.assertEqual(CartItem.objects.count(), 150)
            self.assertEqual(Order.objects.count(), 200)
            self.assertEqual(OrderItem.objects.count(), 400)
            self.assertEqual(Review.objects.count(), 100)
            self.assertTrue(user_model.objects.filter(pk=original.pk,
                                                     username="original").exists())
        self.assertTrue(all(not user.has_usable_password()
                            for user in user_model.objects.filter(username__startswith="demo_seed_")))
        for review in Review.objects.all():
            self.assertTrue(OrderItem.objects.filter(
                order__user=review.user, order__status="completed",
                product=review.product).exists())
