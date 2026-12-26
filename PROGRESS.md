# FITA — Build Progress

## Finished
- **Phase 1: Database & Accounts** (Django 5.2.20 LTS)
  - Core models, `.env` secrets, Django Admin, custom 404/500 pages, account auth & address/profile views.
  - 8 tests passing in `accounts/tests.py`.
- **Phase 2: Products**
  - Indian Rupee (`₹1,29,999`) formatter, local studio image generator, `seed_products` (10 categories, 33 products), home/catalog/detail pages.
  - 4 tests passing in `products/tests.py`.
- **Phase 3: Cart**
  - Persistent user & guest session carts, JSON APIs, guest-to-user merge on login, stock/price-change validation, cart drawer UI.
  - 4 tests passing in `cart/tests.py`.
- **Phase 4: Orders**
  - Login-required checkout (`orders/views.py`, `orders/forms.py`) with 6-digit Indian PIN & 10-digit mobile validation, saved address picker, COD & Demo Online Payment (Simulate Success / Simulate Failure).
  - Server-side price/total recalculation and atomic conditional stock decrement (`orders/services.py`) so stock never goes below zero.
  - Idempotency key duplicate-order protection and user-isolated confirmation page (`orders/confirmation.html`).
  - 6 tests passing in `orders/tests.py` (22 total tests passing).

## Pending
- **Phase 5: Design & Animation** — Kinetic dark minimalism polish, `<canvas>` `requestAnimationFrame` living background, micro-interactions, responsive 360px/768px/1024px/1440px layout, and final `README.md`.

## Files Changed / Created (Phase 4)
- `orders/forms.py`, `orders/services.py`, `orders/views.py`, `orders/urls.py`, `orders/tests.py`
- `config/urls.py`, `templates/orders/checkout.html`, `templates/orders/confirmation.html`, `templates/accounts/profile.html`

## Known Bugs
- None.

## How to Run
```powershell
python manage.py migrate
python manage.py seed_products
python manage.py runserver
```
Run tests:
```powershell
python manage.py test
```
