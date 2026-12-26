from django.urls import path

from . import views

app_name = 'cart'

urlpatterns = [
    path('', views.cart_detail_view, name='detail'),
    path('api/', views.cart_api_get, name='api_get'),
    path('api/add/', views.cart_api_add, name='api_add'),
    path('api/update/', views.cart_api_update, name='api_update'),
    path('api/remove/', views.cart_api_remove, name='api_remove'),
    path('api/acknowledge-price/', views.cart_api_acknowledge_price, name='api_ack_price'),
]
