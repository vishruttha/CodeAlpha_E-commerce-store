# FITA — Build Progress

## Finished
- **Phase 1: Database & Accounts** (Django 5.2.20 LTS)
  - Core models, `.env` secrets, Django Admin, custom 404/500 pages, account auth & address/profile views.
  - 8 tests passing in `accounts/tests.py`.
- **Phase 2: Products**
  - Indian Rupee (`₹1,29,999`) formatter, local studio image generator, `seed_products` (10 categories, 33 products), home/catalog/detail pages.
  - 4 tests passing in `products/tests.py`.
- **Phase 3: Cart**
  - Persistent user & guest session carts with `cart/services.py`, JSON APIs (`/cart/api/*`), and full cart page (`/cart/`).
  - Guest-to-user cart merge on login/register (`merge_guest_cart`), respecting stock caps.
  - Live subtotal, delivery charge (FREE at ₹1,999+, ₹99 below), total, out-of-stock & price-change detection that blocks checkout until resolved.
  - Slide-over cart drawer, badge bump, toast notifications, and double-click/network-error handling in `static/js/cart.js`.
  - 16 total tests passing (`accounts` + `products` + `cart`).

## Pending
- **Phase 4: Orders** — Atomic checkout with conditional stock decrement, idempotency protection, COD & Demo Online Payment (simulate success/failure), confirmation page, concurrency tests.
- **Phase 5: Design & Animation** — Kinetic dark minimalism polish, `<canvas>` `requestAnimationFrame` living background, micro-interactions, responsive layout, and final `README.md`.

## Files Changed / Created (Phase 3)
- `cart/services.py`, `cart/views.py`, `cart/urls.py`, `cart/context_processors.py`, `cart/tests.py`
- `accounts/views.py`, `config/settings.py`, `config/urls.py`
- `templates/base.html`, `templates/cart/cart_detail.html`, `static/js/cart.js`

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
python manage.py test accounts products cart
```
