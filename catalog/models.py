from django.db import models
from django.urls import reverse


class Category(models.Model):
    """Категория товаров (например: Электроника, Одежда)"""
    name = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(max_length=200, unique=True, verbose_name='URL')

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name


class Product(models.Model):
    """Товар в каталоге"""
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name='Категория',
    )
    name = models.CharField(max_length=200, verbose_name='Название')
    slug = models.SlugField(max_length=200, verbose_name='URL')
    description = models.TextField(blank=True, verbose_name='Описание')
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name='Цена')
    image = models.ImageField(upload_to='products/', blank=True, verbose_name='Главное изображение')
    available = models.BooleanField(default=True, verbose_name='В наличии')
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['name']
        unique_together = [('category', 'slug')]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('product_detail', args=[self.slug])

    def published_reviews(self):
        """Отзывы, видимые покупателям (скрытые администратором не в счёт)."""
        # self.reviews — обратная связь от модели Review (related_name='reviews').
        # Импортировать reviews в catalog не нужно, Django создаёт её сам.
        return self.reviews.filter(is_published=True)

    def average_rating(self):
        """Средняя оценка или None, если отзывов ещё нет.

        Считается запросом к БД при каждом вызове. Для карточки товара это
        нормально, но в списке каталога так делать нельзя: получится отдельный
        запрос на каждый товар (проблема N+1 запросов).
        """
        result = self.published_reviews().aggregate(models.Avg('rating'))
        average = result['rating__avg']
        return round(average, 1) if average is not None else None

    def reviews_count(self):
        return self.published_reviews().count()


class ProductImage(models.Model):
    """Дополнительное изображение товара (галерея)"""
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='images',
        verbose_name='Товар',
    )
    image = models.ImageField(upload_to='products/gallery/', verbose_name='Изображение')
    caption = models.CharField(max_length=200, blank=True, verbose_name='Подпись')
    order = models.PositiveIntegerField(default=0, verbose_name='Порядок отображения')

    class Meta:
        verbose_name = 'Изображение товара'
        verbose_name_plural = 'Изображения товаров'
        ordering = ['order']

    def __str__(self):
        return f'Изображение {self.product.name}'
