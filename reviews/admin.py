from django.contrib import admin

from .models import Review


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ['product', 'user', 'rating', 'is_published', 'created']
    list_filter = ['is_published', 'rating', 'created']
    list_editable = ['is_published']  # скрыть отзыв можно прямо из списка
    search_fields = ['text', 'product__name']
    # Товар и автора отзыва менять нельзя: отзыв принадлежит тому, кто его написал.
    readonly_fields = ['product', 'user', 'created', 'updated']

    @admin.action(description='Опубликовать выбранные отзывы')
    def publish(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'Опубликовано отзывов: {updated}')

    @admin.action(description='Скрыть выбранные отзывы')
    def hide(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'Скрыто отзывов: {updated}')

    actions = [publish, hide]
