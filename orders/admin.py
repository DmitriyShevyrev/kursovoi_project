from decimal import Decimal

from django.contrib import admin
from django.db.models import DecimalField, ExpressionWrapper, F, Sum

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['id', 'user', 'status', 'created', 'total_price']
    list_filter = ['status', 'created']
    date_hierarchy = 'created'
    list_editable = ['status']
    inlines = [OrderItemInline]
    actions = ['calculate_revenue']

    def get_queryset(self, request):
        # Цена берётся из позиции заказа, а не из текущего каталога.
        amount = ExpressionWrapper(
            F('items__price') * F('items__quantity'),
            output_field=DecimalField(max_digits=22, decimal_places=2),
        )
        return super().get_queryset(request).annotate(
            total=Sum(amount, default=Decimal('0.00')),
        )

    @admin.display(description='Сумма заказа, руб.', ordering='total')
    def total_price(self, obj):
        return obj.total

    @admin.action(description='Рассчитать выручку по завершённым заказам',
                  permissions=['view'])
    def calculate_revenue(self, request, queryset):
        completed = queryset.filter(status='completed')
        amount = ExpressionWrapper(
            F('price') * F('quantity'),
            output_field=DecimalField(max_digits=22, decimal_places=2),
        )
        total = OrderItem.objects.filter(
            order_id__in=completed.values('pk'),
        ).aggregate(revenue=Sum(amount, default=Decimal('0.00')))['revenue']
        self.message_user(
            request,
            f'Завершённых заказов: {completed.count()}. Выручка: {total:.2f} руб.',
        )
