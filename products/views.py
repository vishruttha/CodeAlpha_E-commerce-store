import json
from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from .models import Category, Product


def home_view(request):
    """Storefront home page with categories and featured products."""
    categories = Category.objects.all()
    featured_products = (
        Product.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('variants')
        .order_by('id')[:8]
    )
    return render(
        request,
        'products/home.html',
        {
            'categories': categories,
            'featured_products': featured_products,
        },
    )


def product_list_view(request):
    """Filterable, searchable, sortable product catalog."""
    products_qs = (
        Product.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('variants')
    )

    query = request.GET.get('q', '').strip()
    category_slug = request.GET.get('category', '').strip()
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'featured').strip()

    if query:
        products_qs = products_qs.filter(
            Q(name__icontains=query)
            | Q(short_description__icontains=query)
            | Q(description__icontains=query)
            | Q(category__name__icontains=query)
        )

    active_category = None
    if category_slug:
        active_category = Category.objects.filter(slug=category_slug).first()
        if active_category:
            products_qs = products_qs.filter(category=active_category)

    if min_price_raw:
        try:
            min_price = Decimal(min_price_raw)
            products_qs = products_qs.filter(base_price__gte=min_price)
        except InvalidOperation:
            pass

    if max_price_raw:
        try:
            max_price = Decimal(max_price_raw)
            products_qs = products_qs.filter(base_price__lte=max_price)
        except InvalidOperation:
            pass

    sort_map = {
        'featured': 'id',
        'price_asc': 'base_price',
        'price_desc': '-base_price',
        'name': 'name',
        'newest': '-created_at',
    }
    products_qs = products_qs.order_by(sort_map.get(sort, 'id'))

    paginator = Paginator(products_qs, 12)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'products/product_list.html',
        {
            'page_obj': page_obj,
            'categories': Category.objects.all(),
            'active_category': active_category,
            'query': query,
            'min_price': min_price_raw,
            'max_price': max_price_raw,
            'sort': sort,
            'total_results': paginator.count,
        },
    )


def product_detail_view(request, slug):
    """Product detail page with gallery, variant selector, specs, and related items."""
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related('variants', 'gallery'),
        slug=slug,
        is_active=True,
    )
    variants = list(product.variants.filter(is_active=True).order_by('id'))
    default_variant = product.get_default_variant()

    variants_data = [
        {
            'id': v.id,
            'sku': v.sku,
            'size': v.size,
            'flavor': v.flavor,
            'weight': v.weight,
            'label': v.label,
            'price': str(v.price),
            'stock': v.stock,
            'low_stock_threshold': v.low_stock_threshold,
            'is_in_stock': v.is_in_stock,
            'is_low_stock': v.is_low_stock,
        }
        for v in variants
    ]

    related_products = (
        Product.objects.filter(category=product.category, is_active=True)
        .exclude(pk=product.pk)
        .select_related('category')
        .prefetch_related('variants')[:4]
    )

    return render(
        request,
        'products/product_detail.html',
        {
            'product': product,
            'variants': variants,
            'default_variant': default_variant,
            'variants_json': json.dumps(variants_data),
            'related_products': related_products,
        },
    )
