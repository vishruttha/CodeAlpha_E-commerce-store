import uuid

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from cart.services import get_or_create_cart, serialize_cart

from .forms import CheckoutForm
from .models import Order
from .services import OrderPlacementError, place_order


@login_required
def checkout_view(request):
    """Render checkout and process atomic order placement."""
    cart = get_or_create_cart(request)
    cart_data = serialize_cart(cart)

    if cart_data['is_empty']:
        messages.info(request, 'Your cart is empty. Add products before checking out.')
        return redirect('cart:detail')

    if cart_data['has_issues']:
        messages.error(request, 'Please resolve the stock or price issues in your cart before checkout.')
        return redirect('cart:detail')

    saved_addresses = request.user.addresses.all()
    default_addr = saved_addresses.filter(is_default=True).first() or saved_addresses.first()

    error_reason = None
    error_next_step = None

    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = place_order(user=request.user, cart=cart, cleaned_data=form.cleaned_data)
                return redirect('orders:confirmation', order_number=order.order_number)
            except OrderPlacementError as exc:
                error_reason = exc.reason
                error_next_step = exc.next_step
                cart_data = serialize_cart(cart)
        else:
            error_reason = 'Invalid address or payment details.'
            error_next_step = 'Please fix the highlighted fields below and submit again.'
    else:
        initial = {'idempotency_key': uuid.uuid4().hex}
        if default_addr:
            initial.update(
                {
                    'full_name': default_addr.full_name,
                    'phone': default_addr.phone,
                    'address_line1': default_addr.address_line1,
                    'address_line2': default_addr.address_line2,
                    'city': default_addr.city,
                    'state': default_addr.state,
                    'pincode': default_addr.pincode,
                }
            )
        else:
            full = f'{request.user.first_name} {request.user.last_name}'.strip()
            initial['full_name'] = full or request.user.username
            if hasattr(request.user, 'profile') and request.user.profile.phone:
                initial['phone'] = request.user.profile.phone
        form = CheckoutForm(initial=initial)

    return render(
        request,
        'orders/checkout.html',
        {
            'form': form,
            'cart_data': cart_data,
            'saved_addresses': saved_addresses,
            'error_reason': error_reason,
            'error_next_step': error_next_step,
        },
    )


@login_required
def order_confirmation_view(request, order_number):
    """Display order confirmation strictly to the owning user."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items'),
        order_number=order_number,
        user=request.user,
    )
    return render(request, 'orders/confirmation.html', {'order': order})
