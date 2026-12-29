import os
import uuid
from datetime import datetime

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Avg, Count, Q
from django.db.models.signals import post_delete
from django.dispatch import receiver


def review_image_upload_path(instance, filename):
    """Store customer review photos under media/reviews/<year>/<month>/<random>.ext."""
    now = datetime.now()
    ext = os.path.splitext(filename)[1].lower() or '.jpg'
    if ext not in ('.jpg', '.jpeg', '.png', '.webp'):
        ext = '.jpg'
    return f'reviews/{now:%Y}/{now:%m}/{uuid.uuid4().hex}{ext}'


class Category(models.Model):
    """Product category for fitness gear and supplements."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)
    description = models.TextField(blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name_plural = 'Categories'
        ordering = ['display_order', 'name']

    def __str__(self):
        return self.name


class Product(models.Model):
    """Core product catalog item."""

    GENDER_CHOICES = [
        ('men', 'Men'),
        ('women', 'Women'),
        ('none', 'Accessories & Equipment'),
    ]

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
    gender = models.CharField(max_length=10, choices=GENDER_CHOICES, default='none', db_index=True)
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    short_description = models.CharField(max_length=220)
    description = models.TextField()
    specifications = models.JSONField(default=dict, blank=True)
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    image = models.ImageField(upload_to='products/', blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    @property
    def total_stock(self):
        return sum(v.stock for v in self.variants.filter(is_active=True))

    def get_default_variant(self):
        """Return first active in-stock variant, or first active variant if all out of stock."""
        active = list(self.variants.filter(is_active=True).order_by('id'))
        for v in active:
            if v.stock > 0:
                return v
        return active[0] if active else None

    def get_rating_summary(self):
        """Server-aggregated average rating and count excluding unapproved reviews."""
        agg = self.reviews.filter(approved=True).aggregate(
            avg_rating=Avg('rating'),
            review_count=Count('id'),
        )
        avg = agg['avg_rating']
        return {
            'avg_rating': round(float(avg), 1) if avg is not None else 0.0,
            'review_count': agg['review_count'] or 0,
        }


class ProductImage(models.Model):
    """Additional gallery images for a product."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='gallery')
    image = models.ImageField(upload_to='products/gallery/')
    alt_text = models.CharField(max_length=150, blank=True)
    display_order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['display_order', 'id']

    def __str__(self):
        return f'{self.product.name} image #{self.id}'


class ProductVariant(models.Model):
    """Purchasable SKU variant with size/flavour/weight and per-variant stock."""

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='variants')
    sku = models.CharField(max_length=64, unique=True)
    size = models.CharField(max_length=40, blank=True)
    flavor = models.CharField(max_length=60, blank=True)
    weight = models.CharField(max_length=40, blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']
        constraints = [
            models.UniqueConstraint(
                fields=['product', 'size', 'flavor', 'weight'],
                name='unique_product_variant_options',
            )
        ]

    @property
    def label(self):
        parts = [p for p in (self.size, self.flavor, self.weight) if p]
        return ' · '.join(parts) if parts else 'Standard'

    @property
    def is_in_stock(self):
        return self.is_active and self.stock > 0

    @property
    def is_low_stock(self):
        return self.is_active and 0 < self.stock <= self.low_stock_threshold

    def __str__(self):
        return f'{self.product.name} ({self.label})'


class Review(models.Model):
    """Verified-purchase product review tied to a delivered OrderItem."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    order_item = models.ForeignKey('orders.OrderItem', on_delete=models.PROTECT, related_name='reviews')
    rating = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    title = models.CharField(max_length=120)
    body = models.TextField()
    approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['user', 'product'], name='unique_user_product_review')
        ]

    def clean(self):
        super().clean()
        if not self.order_item_id:
            raise ValidationError('A verified delivered order item is required.')
        if self.order_item.order.user_id != self.user_id:
            raise ValidationError('You can only review products from your own orders.')
        if self.order_item.order.status != 'DELIVERED':
            raise ValidationError('You can only review products after the order is delivered.')
        if self.order_item.variant.product_id != self.product_id:
            raise ValidationError('Order item does not match this product.')

    def __str__(self):
        return f'{self.product.name} — {self.rating}★ by {self.user.username}'


class ReviewImage(models.Model):
    """Optional customer-uploaded photo attached to a verified Review (max 3 per review)."""

    review = models.ForeignKey(Review, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField(upload_to=review_image_upload_path)
    approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self):
        return f'ReviewImage #{self.id} for {self.review.product.name}'


@receiver(post_delete, sender=ReviewImage)
def delete_review_image_file(sender, instance, **kwargs):
    """Remove review image file from disk when ReviewImage or parent Review is deleted."""
    if instance.image:
        instance.image.delete(save=False)
