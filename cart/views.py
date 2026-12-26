import json

from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_GET, require_POST

from .services import (
    acknowledge_price_change,
    add_to_cart,
    get_or_create_cart,
    remove_cart_item,
    serialize_cart,
    update_cart_item,
)


def _parse_json_or_post(request):
    if request.content_type and 'application/json' in request.content_type:
        try:
            return json.loads(request.body.decode('utf-8') or '{}')
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}
    return request.POST


@require_GET
def cart_detail_view(request):
    """Full-page shopping cart view."""
    cart = get_or_create_cart(request)
    cart_data = serialize_cart(cart)
    return render(request, 'cart/cart_detail.html', {'cart_data': cart_data})


@require_GET
def cart_api_get(request):
    """Return current cart state as JSON."""
    cart = get_or_create_cart(request)
    return JsonResponse({'ok': True, 'cart': serialize_cart(cart)})


@require_POST
def cart_api_add(request):
    """Add a product variant to the cart."""
    data = _parse_json_or_post(request)
    try:
        variant_id = int(data.get('variant_id', 0))
        quantity = int(data.get('quantity', 1))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid variant or quantity.'}, status=400)

    cart = get_or_create_cart(request)
    try:
        cart_data = add_to_cart(cart, variant_id, quantity)
    except ValueError as exc:
        return JsonResponse({'ok': False, 'error': str(exc), 'cart': serialize_cart(cart)}, status=400)

    return JsonResponse({'ok': True, 'message': 'Added to cart.', 'cart': cart_data})


@require_POST
def cart_api_update(request):
    """Update quantity of a cart item."""
    data = _parse_json_or_post(request)
    try:
        item_id = int(data.get('item_id', 0))
        quantity = int(data.get('quantity', 0))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid item or quantity.'}, status=400)

    cart = get_or_create_cart(request)
    try:
        cart_data = update_cart_item(cart, item_id, quantity)
    except ValueError as exc:
        return JsonResponse({'ok': False, 'error': str(exc), 'cart': serialize_cart(cart)}, status=400)

    return JsonResponse({'ok': True, 'cart': cart_data})


@require_POST
def cart_api_remove(request):
    """Remove an item from the cart."""
    data = _parse_json_or_post(request)
    try:
        item_id = int(data.get('item_id', 0))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid item ID.'}, status=400)

    cart = get_or_create_cart(request)
    try:
        cart_data = remove_cart_item(cart, item_id)
    except ValueError as exc:
        return JsonResponse({'ok': False, 'error': str(exc), 'cart': serialize_cart(cart)}, status=400)

    return JsonResponse({'ok': True, 'message': 'Item removed.', 'cart': cart_data})


@require_POST
def cart_api_acknowledge_price(request):
    """Acknowledge updated unit price for a cart item."""
    data = _parse_json_or_post(request)
    try:
        item_id = int(data.get('item_id', 0))
    except (TypeError, ValueError):
        return JsonResponse({'ok': False, 'error': 'Invalid item ID.'}, status=400)

    cart = get_or_create_cart(request)
    try:
        cart_data = acknowledge_price_change(cart, item_id)
    except ValueError as exc:
        return JsonResponse({'ok': False, 'error': str(exc), 'cart': serialize_cart(cart)}, status=400)

    return JsonResponse({'ok': True, 'cart': cart_data})
