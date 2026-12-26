import uuid
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.db.models import F

from cart.services import calculate_delivery
from products.models import ProductVariant
from products.templatetags.currency_tags import format_indian_number

from .models import Order, OrderItem


class OrderPlacementError(Exception):
    """Raised when checkout fails, carrying a clear user-facing reason and next step."""

    def __init__(self, reason, next_step):
        super().__init__(reason)
        self.reason = reason
        self.next_step = next_step


def _generate_order_number():
    return f'FITA-{uuid.uuid4().hex[:8].upper()}'


def place_order(*, user, cart, cleaned_data):
    """
    Atomically validate cart, recalculate totals server-side, conditionally decrement
    variant stock, create Order + OrderItems, and clear the cart.
    """
    idempotency_key = (cleaned_data.get('idempotency_key') or '').strip()
    if idempotency_key:
        existing_order = Order.objects.filter(user=user, idempotency_key=idempotency_key).first()
        if existing_order:
            return existing_order

    payment_method = cleaned_data['payment_method']
    demo_outcome = cleaned_data.get('demo_outcome') or 'success'

    if payment_method == 'DEMO_ONLINE' and demo_outcome == 'failure':
        raise OrderPlacementError(
            reason='Demo online payment failed (simulated failure).',
            next_step='Your cart is intact and no stock was reduced. Retry with "Simulate Success" or switch to Cash on Delivery.',
        )

    try:
        with transaction.atomic():
            # Re-check idempotency inside transaction
            if idempotency_key:
                existing_order = Order.objects.filter(user=user, idempotency_key=idempotency_key).first()
                if existing_order:
                    return existing_order

            cart_items = list(cart.items.select_related('variant__product').order_by('id'))
            if not cart_items:
                raise OrderPlacementError(
                    reason='Your cart is empty.',
                    next_step='Add at least one product to your cart before checking out.',
                )

            subtotal = Decimal('0.00')
            order_items_to_create = []

            for item in cart_items:
                variant = ProductVariant.objects.select_related('product').get(pk=item.variant_id)
                if not variant.is_active or not variant.product.is_active:
                    raise OrderPlacementError(
                        reason=f'"{variant.product.name}" is no longer available.',
                        next_step='Return to your cart and remove the unavailable item.',
                    )

                if item.unit_price_snapshot != variant.price:
                    raise OrderPlacementError(
                        reason=(
                            f'The price of "{variant.product.name}" changed from '
                            f'{format_indian_number(item.unit_price_snapshot)} to '
                            f'{format_indian_number(variant.price)}.'
                        ),
                        next_step='Review and accept the updated price in your cart before placing the order.',
                    )

                # Conditional atomic stock decrement so stock never goes below zero
                updated_rows = ProductVariant.objects.filter(
                    pk=variant.pk,
                    is_active=True,
                    stock__gte=item.quantity,
                ).update(stock=F('stock') - item.quantity)

                if updated_rows == 0:
                    current = ProductVariant.objects.get(pk=variant.pk)
                    if current.stock == 0:
                        raise OrderPlacementError(
                            reason=f'"{variant.product.name} ({variant.label})" just went out of stock.',
                            next_step='Remove this item from your cart to continue with the remaining items.',
                        )
                    raise OrderPlacementError(
                        reason=(
                            f'Not enough stock for "{variant.product.name} ({variant.label})": '
                            f'requested {item.quantity}, but only {current.stock} left.'
                        ),
                        next_step='Update the quantity in your cart and try checking out again.',
                    )

                subtotal += variant.price * item.quantity
                order_items_to_create.append(
                    {
                        'variant': variant,
                        'product_name': variant.product.name,
                        'variant_label': variant.label,
                        'price_at_purchase': variant.price,
                        'quantity': item.quantity,
                    }
                )

            delivery_charge = calculate_delivery(subtotal)
            total = subtotal + delivery_charge
            payment_status = 'PAID' if payment_method == 'DEMO_ONLINE' else 'PENDING'

            order = Order.objects.create(
                order_number=_generate_order_number(),
                user=user,
                idempotency_key=idempotency_key or None,
                full_name=cleaned_data['full_name'],
                phone=cleaned_data['phone'],
                address_line1=cleaned_data['address_line1'],
                address_line2=cleaned_data.get('address_line2', ''),
                city=cleaned_data['city'],
                state=cleaned_data['state'],
                pincode=cleaned_data['pincode'],
                payment_method=payment_method,
                payment_status=payment_status,
                status='PLACED',
                subtotal=subtotal,
                delivery_charge=delivery_charge,
                total=total,
            )

            OrderItem.objects.bulk_create(
                [OrderItem(order=order, **oi) for oi in order_items_to_create]
            )

            # Clear cart only after order and stock updates succeed
            cart.items.all().delete()
            return order
    except IntegrityError:
        # Handle race condition on idempotency_key
        if idempotency_key:
            existing_order = Order.objects.filter(user=user, idempotency_key=idempotency_key).first()
            if existing_order:
                return existing_order
        raise OrderPlacementError(
            reason='A server conflict occurred while placing your order.',
            next_step='Check your order history or try again.',
        )
