from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from cart.services import merge_guest_cart
from orders.models import Order

from .forms import AddressForm, LoginForm, ProfileForm, RegisterForm
from .models import Address


def register_view(request):
    """Register a new customer account with hashed password."""
    if request.user.is_authenticated:
        return redirect('accounts:profile')

    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            guest_session_key = request.session.session_key
            user = form.save()
            login(request, user)
            merge_guest_cart(guest_session_key, user)
            messages.success(request, f'Welcome to FITA, {user.first_name or user.username}!')
            next_url = request.POST.get('next') or request.GET.get('next')
            return redirect(next_url or 'products:home')
    else:
        form = RegisterForm()

    return render(request, 'accounts/register.html', {'form': form})


def login_view(request):
    """Authenticate an existing user."""
    if request.user.is_authenticated:
        return redirect('accounts:profile')

    if request.method == 'POST':
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            guest_session_key = request.session.session_key
            user = form.get_user()
            login(request, user)
            merge_guest_cart(guest_session_key, user)
            messages.success(request, f'Signed in as {user.username}.')
            next_url = request.POST.get('next') or request.GET.get('next')
            return redirect(next_url or 'products:home')
    else:
        form = LoginForm(request)

    return render(request, 'accounts/login.html', {'form': form})


@require_POST
def logout_view(request):
    """Log out the current user via POST for CSRF protection."""
    logout(request)
    messages.info(request, 'You have been signed out.')
    return redirect('products:home')


@login_required
def profile_view(request):
    """Display and update user profile, saved addresses, and order history."""
    profile = request.user.profile
    if request.method == 'POST':
        profile_form = ProfileForm(request.POST, instance=profile, user=request.user)
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Profile updated.')
            return redirect('accounts:profile')
    else:
        profile_form = ProfileForm(instance=profile, user=request.user)

    addresses = request.user.addresses.all()
    address_form = AddressForm()
    orders = Order.objects.filter(user=request.user).prefetch_related('items')

    return render(
        request,
        'accounts/profile.html',
        {
            'profile_form': profile_form,
            'address_form': address_form,
            'addresses': addresses,
            'orders': orders,
        },
    )


@login_required
@require_POST
def address_create_view(request):
    """Save a new delivery address for the logged-in user."""
    form = AddressForm(request.POST)
    if form.is_valid():
        address = form.save(commit=False)
        address.user = request.user
        # Make first address default automatically
        if not request.user.addresses.exists():
            address.is_default = True
        address.save()
        messages.success(request, 'Address saved.')
    else:
        for field, errors in form.errors.items():
            for err in errors:
                messages.error(request, f'{field}: {err}')
    return redirect('accounts:profile')


@login_required
@require_POST
def address_delete_view(request, pk):
    """Delete an address owned by the logged-in user."""
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    messages.info(request, 'Address removed.')
    return redirect('accounts:profile')


@login_required
@require_POST
def address_set_default_view(request, pk):
    """Mark an address owned by the logged-in user as default."""
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.is_default = True
    address.save()
    messages.success(request, 'Default address updated.')
    return redirect('accounts:profile')
