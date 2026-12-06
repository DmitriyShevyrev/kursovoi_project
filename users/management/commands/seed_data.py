"""Populate a teaching database without changing existing records."""
from datetime import timedelta
from random import Random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from cart.models import Cart, CartItem
from catalog.models import Product
from orders.models import Order, OrderItem
from reviews.models import Review
from users.models import Profile


class Command(BaseCommand):
    help = "Создаёт синтетические данные для учебной базы магазина."

    def add_arguments(self, parser):
        parser.add_argument("--users", type=int, default=100)

    @transaction.atomic
    def handle(self, *args, **options):
        count = options["users"]
        if not 1 <= count <= 1000:
            raise CommandError("--users должен быть от 1 до 1000.")
        products = list(Product.objects.filter(available=True).order_by("pk"))
        if len(products) < 2:
            raise CommandError("Сначала добавьте не менее двух доступных товаров.")

        User = get_user_model()
        names = ["Алексей", "Иван", "Анна", "Мария", "Сергей", "Елена",
                 "Павел", "Ольга", "Николай", "Наталья"]
        cities = ["Москва", "Казань", "Тула", "Самара", "Пермь"]
        reviews = {
            3: "Товар соответствует описанию, но ожидания были немного выше.",
            4: "Хороший товар, покупкой доволен.",
            5: "Всё соответствует описанию. Покупкой доволен, рекомендую.",
        }
        added = 0
        added_rows = 0
        now = timezone.now()
        for i in range(1, count + 1):
            username = f"demo_seed_{i:04d}"
            email = f"{username}@example.invalid"
            existing = User.objects.filter(username=username).first()
            if existing:
                if existing.email != email or existing.has_usable_password() or existing.is_staff or existing.is_superuser:
                    raise CommandError(f"Имя {username} занято; существующие записи не изменены.")
                continue

            rng = Random(i)
            first = names[(i - 1) % len(names)]
            last = f"Тестовый {i:04d}"
            city = cities[(i - 1) % len(cities)]
            address = f"г. {city}, учебный адрес № {i}"
            user = User(username=username, email=email, first_name=first,
                        last_name=last, date_joined=now - timedelta(days=180))
            user.set_unusable_password()
            user.save()
            Profile.objects.update_or_create(user=user, defaults={
                "first_name": first, "last_name": last, "city": city,
                "address": address,
            })
            cart, _ = Cart.objects.get_or_create(user=user)
            for product in rng.sample(products, 1 + (i % 2)):
                CartItem.objects.create(cart=cart, product=product,
                                        quantity=rng.randint(1, 3))

            for number in range(2):
                status = "completed" if number == 0 else rng.choice(
                    ["created", "paid", "shipped", "completed", "cancelled"])
                order = Order.objects.create(user=user, first_name=first,
                                             last_name=last, address=address,
                                             status=status)
                ordered = rng.sample(products, 2)
                for product in ordered:
                    OrderItem.objects.create(order=order, product=product,
                                             price=product.price,
                                             quantity=rng.randint(1, 3))
                date = now - timedelta(days=rng.randint(30, 120) if number == 0
                                       else rng.randint(1, 29))
                Order.objects.filter(pk=order.pk).update(created=date, updated=date)
                if number == 0:
                    product = ordered[0]
                    rating = rng.choice([3, 4, 4, 5, 5, 5])
                    review = Review.objects.create(
                        user=user, product=product, rating=rating,
                        text="Демонстрационный отзыв: " + reviews[rating],
                    )
                    Review.objects.filter(pk=review.pk).update(
                        created=date + timedelta(days=1), updated=date + timedelta(days=1))
            added += 1
            added_rows += 10 + (1 + i % 2)

        self.stdout.write(self.style.SUCCESS(
            f"Создано новых демонстрационных пользователей: {added}. "
            f"Пропущено уже существующих: {count - added}. "
            f"Добавлено записей предметной области: {added_rows}."
        ))
