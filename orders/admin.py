from django.contrib import admin

from .models import Order, OrderItem


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('variant', 'product_name', 'variant_label', 'price_at_purchase', 'quantity')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'user',
        'status',
        'payment_method',
        'payment_status',
        'total',
        'created_at',
    )
    list_filter = ('status', 'payment_method', 'payment_status', 'created_at')
    search_fields = ('order_number', 'user__username', 'full_name', 'phone', 'pincode')
    list_editable = ('status',)
    readonly_fields = ('order_number', 'subtotal', 'delivery_charge', 'total', 'idempotency_key')
    inlines = [OrderItemInline]
