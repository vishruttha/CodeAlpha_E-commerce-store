from decimal import Decimal

from django.db import transaction

from products.models import ProductVariant
from products.templatetags.currency_tags import format_indian_number

from .models import Cart, CartItem

FREE_DELIVERY_THRESHOLD = Decimal('1999.00')
STANDARD_DELIVERY_CHARGE = Decimal('99.00')


def _ensure_session_key(request):
    if not request.session.session_key:
        request.session.create()
    return request.session.session_key


def get_or_create_cart(request):
    """Return the active Cart for the logged-in user or guest session."""
    if request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart
    session_key = _ensure_session_key(request)
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user=None)
    return cart


def merge_guest_cart(guest_session_key, user):
    """Merge any guest session cart items into the authenticated user's cart."""
    if not guest_session_key or not user or not user.is_authenticated:
        return

    guest_cart = Cart.objects.filter(session_key=guest_session_key, user=None).first()
    if not guest_cart:
        return

    user_cart, _ = Cart.objects.get_or_create(user=user)
    with transaction.atomic():
        for guest_item in guest_cart.items.select_related('variant'):
            variant = guest_item.variant
            if not variant.is_active or variant.stock <= 0:
                continue
            existing = CartItem.objects.filter(cart=user_cart, variant=variant).first()
            if existing:
                new_qty = min(existing.quantity + guest_item.quantity, variant.stock)
                existing.quantity = max(1, new_qty)
                existing.unit_price_snapshot = variant.price
                existing.save()
            else:
                CartItem.objects.create(
                    cart=user_cart,
                    variant=variant,
                    quantity=min(guest_item.quantity, variant.stock),
                    unit_price_snapshot=variant.price,
                )
        guest_cart.delete()


def calculate_delivery(subtotal):
    if subtotal <= Decimal('0.00'):
        return Decimal('0.00')
    if subtotal >= FREE_DELIVERY_THRESHOLD:
        return Decimal('0.00')
    return STANDARD_DELIVERY_CHARGE


def serialize_cart(cart):
    """Serialize cart items, totals, and stock/price validation issues."""
    items_qs = cart.items.select_related('variant__product').order_by('added_at', 'id')
    items = []
    subtotal = Decimal('0.00')
    item_count = 0
    has_issues = False

    for item in items_qs:
        variant = item.variant
        product = variant.product
        issue = None
        issue_type = None

        if not variant.is_active or not product.is_active or variant.stock == 0:
            issue_type = 'out_of_stock'
            issue = 'Out of stock — remove this item to proceed.'
            has_issues = True
        elif item.quantity > variant.stock:
            issue_type = 'insufficient_stock'
            issue = f'Only {variant.stock} left in stock — reduce quantity.'
            has_issues = True
        elif item.price_changed:
            issue_type = 'price_changed'
            old_fmt = format_indian_number(item.unit_price_snapshot)
            new_fmt = format_indian_number(variant.price)
            issue = f'Price changed from {old_fmt} to {new_fmt} — accept new price to proceed.'
            has_issues = True

        line_total = variant.price * item.quantity
        subtotal += line_total
        item_count += item.quantity

        items.append(
            {
                'id': item.id,
                'variant_id': variant.id,
                'product_id': product.id,
                'product_name': product.name,
                'product_slug': product.slug,
                'variant_label': variant.label,
                'image_url': product.image.url if product.image else '',
                'unit_price': str(variant.price),
                'unit_price_formatted': format_indian_number(variant.price),
                'quantity': item.quantity,
                'max_stock': variant.stock,
                'line_total': str(line_total),
                'line_total_formatted': format_indian_number(line_total),
                'issue': issue,
                'issue_type': issue_type,
            }
        )

    delivery_charge = calculate_delivery(subtotal)
    total = subtotal + delivery_charge

    return {
        'items': items,
        'item_count': item_count,
        'subtotal': str(subtotal),
        'subtotal_formatted': format_indian_number(subtotal),
        'delivery_charge': str(delivery_charge),
        'delivery_charge_formatted': 'FREE' if delivery_charge == 0 and subtotal > 0 else format_indian_number(delivery_charge),
        'total': str(total),
        'total_formatted': format_indian_number(total),
        'free_delivery_threshold': format_indian_number(FREE_DELIVERY_THRESHOLD),
        'has_issues': has_issues,
        'is_empty': len(items) == 0,
    }


def add_to_cart(cart, variant_id, quantity=1):
    """Add quantity of a variant to cart, enforcing stock limits."""
    if quantity < 1:
        raise ValueError('Quantity must be at least 1.')

    variant = ProductVariant.objects.select_related('product').filter(
        pk=variant_id, is_active=True, product__is_active=True
    ).first()
    if not variant:
        raise ValueError('Selected product option is unavailable.')

    if variant.stock <= 0:
        raise ValueError(f'{variant.product.name} ({variant.label}) is out of stock.')

    item = CartItem.objects.filter(cart=cart, variant=variant).first()
    new_qty = (item.quantity if item else 0) + quantity
    if new_qty > variant.stock:
        raise ValueError(
            f'Cannot add {quantity} more. Only {variant.stock} in stock'
            + (f' (you already have {item.quantity} in your cart).' if item else '.')
        )

    if item:
        item.quantity = new_qty
        item.unit_price_snapshot = variant.price
        item.save()
    else:
        CartItem.objects.create(
            cart=cart,
            variant=variant,
            quantity=quantity,
            unit_price_snapshot=variant.price,
        )
    return serialize_cart(cart)


def update_cart_item(cart, item_id, quantity):
    """Update cart item quantity (or remove if 0), enforcing stock limits."""
    item = CartItem.objects.select_related('variant__product').filter(pk=item_id, cart=cart).first()
    if not item:
        raise ValueError('Cart item not found.')

    if quantity <= 0:
        item.delete()
        return serialize_cart(cart)

    variant = item.variant
    if not variant.is_active or variant.stock <= 0:
        raise ValueError('This item is currently out of stock. Please remove it.')

    if quantity > variant.stock:
        raise ValueError(f'Only {variant.stock} units available in stock.')

    item.quantity = quantity
    item.unit_price_snapshot = variant.price
    item.save()
    return serialize_cart(cart)


def remove_cart_item(cart, item_id):
    """Remove an item from the cart."""
    deleted, _ = CartItem.objects.filter(pk=item_id, cart=cart).delete()
    if not deleted:
        raise ValueError('Cart item not found.')
    return serialize_cart(cart)


def acknowledge_price_change(cart, item_id):
    """Sync unit_price_snapshot to current variant price after user review."""
    item = CartItem.objects.select_related('variant').filter(pk=item_id, cart=cart).first()
    if not item:
        raise ValueError('Cart item not found.')
    item.unit_price_snapshot = item.variant.price
    item.save()
    return serialize_cart(cart)
