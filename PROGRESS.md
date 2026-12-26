# FITA — Build Progress

## Finished
- **Phase 1: Database & Accounts** (Upgraded to Django 5.2.20 LTS)
  - Core models (`Profile`, `Address`, `Category`, `Product`, `ProductImage`, `ProductVariant`, `Cart`, `CartItem`, `Order`, `OrderItem`), `.env` secrets, Django Admin, custom 404/500 pages, account auth & address/profile views.
  - 8 tests passing in `accounts/tests.py`.
- **Phase 2: Products**
  - Implemented Indian Rupee (`₹1,29,999`) formatter template filter `inr` in `products/templatetags/currency_tags.py`.
  - Built local studio product image generator (`products/image_generator.py`) and `seed_products` management command seeding **10 categories** and **33 products** with variants (size, flavour, weight), low-stock, and out-of-stock states.
  - Built home page, filterable/searchable/sortable catalog (`products:list`), and product detail page (`products:detail`) with gallery switcher, dynamic variant selector, specs table, and related items.
  - 12 total tests passing (`accounts` + `products`).

## Pending
- **Phase 3: Cart** — JSON cart endpoints, guest-to-user cart merge on login, stock & price-change checks, cart drawer UI.
- **Phase 4: Orders** — Atomic checkout with conditional stock decrement, idempotency protection, COD & Demo Online Payment, confirmation page, concurrency tests.
- **Phase 5: Design & Animation** — Kinetic dark minimalism polish, `<canvas>` `requestAnimationFrame` living background, micro-interactions, responsive layout, and final `README.md`.

## Files Changed / Created (Phase 2)
- `products/models.py`, `products/views.py`, `products/urls.py`, `products/tests.py`
- `products/templatetags/__init__.py`, `products/templatetags/currency_tags.py`
- `products/image_generator.py`, `products/management/commands/seed_products.py`
- `templates/base.html`, `templates/products/home.html`, `templates/products/product_list.html`, `templates/products/product_detail.html`, `templates/products/includes/product_card.html`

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
python manage.py test accounts products
```
