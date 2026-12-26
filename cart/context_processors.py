from .models import Cart


def cart_summary(request):
    """Inject current cart item count into all templates without creating empty DB rows on GET."""
    count = 0
    if request.user.is_authenticated:
        cart = Cart.objects.filter(user=request.user).first()
    elif request.session.session_key:
        cart = Cart.objects.filter(session_key=request.session.session_key, user=None).first()
    else:
        cart = None

    if cart:
        count = sum(item.quantity for item in cart.items.all())

    return {'cart_item_count': count}
