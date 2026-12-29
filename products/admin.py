from django.contrib import admin
from django.utils.html import format_html

from .models import Category, Product, ProductImage, ProductVariant, Review, ReviewImage


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


class ReviewImageInline(admin.TabularInline):
    model = ReviewImage
    extra = 0
    readonly_fields = ('thumbnail_preview', 'created_at')
    fields = ('thumbnail_preview', 'image', 'approved', 'created_at')

    @admin.display(description='Preview')
    def thumbnail_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:64px;width:64px;object-fit:cover;border-radius:6px;" />', obj.image.url)
        return '—'


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'display_order')
    prepopulated_fields = {'slug': ('name',)}
    ordering = ('display_order', 'name')


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'gender', 'base_price', 'is_active', 'total_stock')
    list_filter = ('gender', 'category', 'is_active')
    search_fields = ('name', 'short_description')
    prepopulated_fields = {'slug': ('name',)}
    inlines = [ProductVariantInline, ProductImageInline]


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = ('sku', 'product', 'size', 'flavor', 'weight', 'price', 'stock', 'is_active')
    list_filter = ('is_active', 'product__gender', 'product__category')
    search_fields = ('sku', 'product__name')
    list_editable = ('price', 'stock', 'is_active')


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'user', 'rating', 'title', 'approved', 'created_at')
    list_filter = ('approved', 'rating', 'created_at')
    search_fields = ('product__name', 'user__username', 'title', 'body')
    list_editable = ('approved',)
    inlines = [ReviewImageInline]


@admin.register(ReviewImage)
class ReviewImageAdmin(admin.ModelAdmin):
    list_display = ('id', 'review', 'thumbnail_preview', 'approved', 'created_at')
    list_filter = ('approved', 'created_at')
    list_editable = ('approved',)
    readonly_fields = ('thumbnail_preview', 'created_at')

    @admin.display(description='Photo')
    def thumbnail_preview(self, obj):
        if obj.image:
            return format_html('<img src="{}" style="height:64px;width:64px;object-fit:cover;border-radius:6px;" />', obj.image.url)
        return '—'
