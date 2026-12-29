import json
from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Prefetch, Q
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import ReviewForm
from .models import Category, Product, Review, ReviewImage
from .review_services import get_delivered_order_item, validate_and_process_review_photos

GENDER_LABELS = {
    'men': 'Men',
    'women': 'Women',
    'none': 'Accessories & Equipment',
}


def _annotate_ratings(queryset):
    return queryset.annotate(
        avg_rating=Avg('reviews__rating', filter=Q(reviews__approved=True)),
        review_count=Count('reviews', filter=Q(reviews__approved=True), distinct=True),
    )


def home_view(request):
    """Storefront home page with gender sections, categories, and featured products."""
    categories = Category.objects.all()
    featured_products = _annotate_ratings(
        Product.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('variants')
        .order_by('id')
    )[:8]
    return render(
        request,
        'products/home.html',
        {
            'categories': categories,
            'featured_products': featured_products,
        },
    )


def product_list_view(request):
    """Filterable, searchable, sortable product catalog with gender separation."""
    products_qs = _annotate_ratings(
        Product.objects.filter(is_active=True)
        .select_related('category')
        .prefetch_related('variants')
    )

    query = request.GET.get('q', '').strip()
    gender = request.GET.get('gender', '').strip().lower()
    category_slug = request.GET.get('category', '').strip()
    min_price_raw = request.GET.get('min_price', '').strip()
    max_price_raw = request.GET.get('max_price', '').strip()
    sort = request.GET.get('sort', 'featured').strip()

    if gender in GENDER_LABELS:
        products_qs = products_qs.filter(gender=gender)
    else:
        gender = ''

    # Scope category filter options to active products (and selected gender if any)
    cat_filter = {'products__is_active': True}
    if gender:
        cat_filter['products__gender'] = gender
    available_categories = Category.objects.filter(**cat_filter).distinct()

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
            products_qs = products_qs.filter(base_price__gte=Decimal(min_price_raw))
        except InvalidOperation:
            pass

    if max_price_raw:
        try:
            products_qs = products_qs.filter(base_price__lte=Decimal(max_price_raw))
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
            'categories': available_categories,
            'active_category': active_category,
            'gender': gender,
            'gender_label': GENDER_LABELS.get(gender, ''),
            'query': query,
            'min_price': min_price_raw,
            'max_price': max_price_raw,
            'sort': sort,
            'total_results': paginator.count,
        },
    )


def _build_detail_context(request, product, review_form=None, photo_errors=None):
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

    related_products = _annotate_ratings(
        Product.objects.filter(category=product.category, gender=product.gender, is_active=True)
        .exclude(pk=product.pk)
        .select_related('category')
        .prefetch_related('variants')
    )[:4]

    approved_images_prefetch = Prefetch(
        'images',
        queryset=ReviewImage.objects.filter(approved=True).order_by('created_at', 'id'),
    )
    reviews = list(
        product.reviews.filter(approved=True)
        .select_related('user')
        .prefetch_related(approved_images_prefetch)
        .order_by('-created_at')
    )
    customer_photos = list(
        ReviewImage.objects.filter(
            review__product=product,
            review__approved=True,
            approved=True,
        )
        .select_related('review__user')
        .order_by('-created_at')[:8]
    )
    rating_summary = product.get_rating_summary()

    eligible_order_item = get_delivered_order_item(request.user, product)
    user_review = None
    if request.user.is_authenticated:
        user_review = Review.objects.filter(user=request.user, product=product).prefetch_related('images').first()

    if review_form is None:
        review_form = ReviewForm(instance=user_review) if user_review else ReviewForm()

    return {
        'product': product,
        'gender_label': GENDER_LABELS.get(product.gender, 'Accessories & Equipment'),
        'variants': variants,
        'default_variant': default_variant,
        'variants_json': json.dumps(variants_data),
        'related_products': related_products,
        'reviews': reviews,
        'customer_photos': customer_photos,
        'rating_summary': rating_summary,
        'can_review': eligible_order_item is not None,
        'user_review': user_review,
        'review_form': review_form,
        'photo_errors': photo_errors or [],
    }


def product_detail_view(request, slug):
    """Product detail page with gallery, variant selector, specs, verified reviews, and photos."""
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related('variants', 'gallery'),
        slug=slug,
        is_active=True,
    )
    context = _build_detail_context(request, product)
    return render(request, 'products/product_detail.html', context)


@login_required
@require_POST
def review_submit_view(request, slug):
    """Create or update a verified-purchase review with optional photos."""
    product = get_object_or_404(Product, slug=slug, is_active=True)
    eligible_order_item = get_delivered_order_item(request.user, product)
    if not eligible_order_item:
        return HttpResponseForbidden('Only customers who bought this product can review it.')

    existing_review = Review.objects.filter(user=request.user, product=product).first()
    review_instance = existing_review or Review(
        user=request.user,
        product=product,
        order_item=eligible_order_item,
    )
    form = ReviewForm(request.POST, instance=review_instance)
    existing_photo_count = existing_review.images.count() if existing_review else 0
    uploaded_photos = request.FILES.getlist('photos')
    processed_photos, photo_errors = validate_and_process_review_photos(
        uploaded_photos,
        existing_count=existing_photo_count,
    )

    if form.is_valid() and not photo_errors:
        try:
            with transaction.atomic():
                review = form.save(commit=False)
                review.user = request.user
                review.product = product
                if not review.order_item_id:
                    review.order_item = eligible_order_item
                review.full_clean()
                review.save()

                for content_file in processed_photos:
                    ReviewImage.objects.create(review=review, image=content_file)

            messages.success(
                request,
                'Your review was updated.' if existing_review else 'Thank you! Your verified review has been posted.',
            )
            return redirect('products:detail', slug=product.slug)
        except ValidationError as exc:
            form.add_error(None, exc)

    context = _build_detail_context(
        request,
        product,
        review_form=form,
        photo_errors=photo_errors,
    )
    return render(request, 'products/product_detail.html', context, status=400)


@login_required
@require_POST
def review_photo_delete_view(request, pk):
    """Allow the review author (with delivered purchase) to delete their own review photo."""
    photo = get_object_or_404(ReviewImage.objects.select_related('review__product'), pk=pk)
    if photo.review.user_id != request.user.id:
        return HttpResponseForbidden('You can only delete your own review photos.')
    if not get_delivered_order_item(request.user, photo.review.product):
        return HttpResponseForbidden('Only verified buyers can manage review photos.')

    slug = photo.review.product.slug
    photo.delete()
    messages.info(request, 'Review photo removed.')
    return redirect('products:detail', slug=slug)
