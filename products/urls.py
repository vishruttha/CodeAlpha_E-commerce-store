from django.urls import path

from . import views

app_name = 'products'

urlpatterns = [
    path('', views.home_view, name='home'),
    path('products/', views.product_list_view, name='list'),
    path('products/review-photos/<int:pk>/delete/', views.review_photo_delete_view, name='review_photo_delete'),
    path('products/<slug:slug>/', views.product_detail_view, name='detail'),
    path('products/<slug:slug>/review/', views.review_submit_view, name='review_submit'),
]
