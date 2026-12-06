from django.urls import path

from . import views

urlpatterns = [
    # Отзыв привязан к товару, поэтому адрес продолжает адрес карточки:
    # /product/<slug>/review/
    path('product/<slug:slug>/review/', views.review_create, name='review_create'),
]
