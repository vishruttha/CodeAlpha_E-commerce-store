from django.db import models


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

    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name='products')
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
