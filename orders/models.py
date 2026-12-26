from django.contrib.auth.models import User
from django.db import models

from products.models import ProductVariant


class Order(models.Model):
    """Customer order with server-calculated totals and idempotency protection."""

    PAYMENT_METHOD_CHOICES = [
        ('COD', 'Cash on Delivery'),
        ('DEMO_ONLINE', 'Demo Online Payment'),
    ]
    PAYMENT_STATUS_CHOICES = [
        ('PENDING', 'Pending'),
        ('PAID', 'Paid'),
        ('FAILED', 'Failed'),
    ]
    STATUS_CHOICES = [
        ('PLACED', 'Placed'),
        ('PROCESSING', 'Processing'),
        ('SHIPPED', 'Shipped'),
        ('DELIVERED', 'Delivered'),
        ('CANCELLED', 'Cancelled'),
    ]

    order_number = models.CharField(max_length=32, unique=True)
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='orders')
    idempotency_key = models.CharField(max_length=64, unique=True, null=True, blank=True)

    full_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=10)
    address_line1 = models.CharField(max_length=255)
    address_line2 = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=100)
    pincode = models.CharField(max_length=6)

    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES)
    payment_status = models.CharField(
        max_length=20, choices=PAYMENT_STATUS_CHOICES, default='PENDING'
    )
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='PLACED')

    subtotal = models.DecimalField(max_digits=10, decimal_places=2)
    delivery_charge = models.DecimalField(max_digits=10, decimal_places=2)
    total = models.DecimalField(max_digits=10, decimal_places=2)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'Order {self.order_number} ({self.user.username})'


class OrderItem(models.Model):
    """Snapshot of each item in an order at the time of purchase."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(ProductVariant, on_delete=models.PROTECT)
    product_name = models.CharField(max_length=200)
    variant_label = models.CharField(max_length=150, blank=True)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()

    @property
    def line_total(self):
        return self.price_at_purchase * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.product_name} @ ₹{self.price_at_purchase}'
