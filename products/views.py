from django.shortcuts import render


def home_view(request):
    """Home page view (catalog & hero will be expanded in Phase 2)."""
    return render(request, 'products/home.html')
