# FITA — Build Progress

## Finished
- **Phase 1: Database & Accounts** (Django 5.2.20 LTS)
  - Core models (`Profile`, `Address`, `Category`, `Product`, `ProductImage`, `ProductVariant`, `Cart`, `CartItem`, `Order`, `OrderItem`), `.env` secrets, Django Admin, custom 404/500 pages, account auth & address/profile views.
  - 8 tests passing in `accounts/tests.py`.
- **Phase 2: Products**
  - Indian Rupee (`₹1,29,999`) formatter, local studio image generator, `seed_products` (10 categories, 33 products), home/catalog/detail pages.
  - 4 tests passing in `products/tests.py`.
- **Phase 3: Cart**
  - Persistent user & guest session carts, JSON APIs, guest-to-user merge on login, stock/price-change validation, slide-over cart drawer UI.
  - 4 tests passing in `cart/tests.py`.
- **Phase 4: Orders**
  - Login-required checkout, 6-digit Indian PIN & 10-digit phone validation, COD & Demo Online Payment (Simulate Success / Simulate Failure), server-side recalculation, atomic conditional stock decrement, idempotency protection, and confirmation page.
  - 6 tests passing in `orders/tests.py`.
- **Phase 5: Design & Animation**
  - Kinetic dark minimalism CSS (`static/css/main.css`), responsive 4/3/2/1-column product grid with `object-fit: contain` & 2-line title clamping, `<canvas>` `requestAnimationFrame` living background (`static/js/kinetic-bg.js`) with cursor lighting, parallax, hidden-tab pause, mobile reduction, and `prefers-reduced-motion` support.
  - Complete `README.md` with setup, seed, run commands, and verification checklist.
  - Full suite: **22 tests passing** (`python manage.py test`) and `python manage.py check` clean.

## Pending
- Manual visual & browser verification by user (see checklist in `README.md`).

## Files Changed / Created (Phase 5)
- `static/js/kinetic-bg.js`, `static/css/main.css`, `templates/base.html`
- `PROGRESS.md`, `README.md`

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
