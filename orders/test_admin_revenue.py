from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from catalog.models import Category, Product
from orders.models import Order, OrderItem


class RevenueAdminTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_superuser(
            username='test_admin_revenue', password='Local-test-password-23')
        self.client.force_login(self.user)
        category = Category.objects.create(name='Тест', slug='test')
        self.product = Product.objects.create(
            name='Товар', slug='item', category=category, price=999, available=True)
        self.url = reverse('admin:orders_order_changelist')

    def create_order(self, status, price, quantity):
        order = Order.objects.create(user=self.user, status=status,
                                     first_name='Тест', last_name='Тест',
                                     address='Учебный адрес')
        OrderItem.objects.create(order=order, product=self.product,
                                 price=Decimal(price), quantity=quantity)
        return order

    def test_selected_completed_orders_use_historical_prices(self):
        completed = self.create_order('completed', '12.50', 3)
        cancelled = self.create_order('cancelled', '100', 2)
        self.create_order('completed', '999', 1)
        response = self.client.post(self.url, {
            'action': 'calculate_revenue',
            '_selected_action': [completed.pk, cancelled.pk],
        }, follow=True)
        self.assertContains(response, 'Завершённых заказов: 1. Выручка: 37.50 руб.')
        self.assertEqual(Order.objects.count(), 3)

    def test_date_filter_limits_report_and_no_completed_is_zero(self):
        old = self.create_order('completed', '42', 1)
        Order.objects.filter(pk=old.pk).update(created=timezone.now().replace(year=2020))
        current = self.create_order('paid', '100', 1)
        response = self.client.post(self.url + '?created__year=' + str(timezone.localdate().year), {
            'action': 'calculate_revenue',
            '_selected_action': [old.pk, current.pk],
            'select_across': '1',
        }, follow=True)
        self.assertContains(response, 'Завершённых заказов: 0. Выручка: 0.00 руб.')
