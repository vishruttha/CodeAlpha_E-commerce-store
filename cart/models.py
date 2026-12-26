from django.contrib.auth.models import User
from django.db import models

from products.models import ProductVariant


class Cart(models.Model):
    """Shopping cart bound to either an authenticated user or a guest session."""

    user = models.OneToOneField(
        User, null=True, blank=True, on_delete=models.CASCADE, related_name='cart'
    )
    session_key = models.CharField(max_length=40, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        owner = self.user.username if self.user else f'session:{self.session_key}'
        return f'Cart({owner})'


class CartItem(models.Model):
    """Line item inside a Cart, storing a price snapshot to detect price changes."""

    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='items')
    variant = models.ForeignKey(ProductVariant, on_delete=models.CASCADE)
    quantity = models.PositiveIntegerField(default=1)
    unit_price_snapshot = models.DecimalField(max_digits=10, decimal_places=2)
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['cart', 'variant'], name='unique_cart_variant')
        ]

    @property
    def price_changed(self):
        return self.unit_price_snapshot != self.variant.price

    @property
    def line_total(self):
        return self.variant.price * self.quantity

    def __str__(self):
        return f'{self.quantity} x {self.variant}'
