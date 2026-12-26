# FITA — Build Progress

## Finished
- **Phase 1: Database & Accounts**
  - Initialized Django 5.0.1 project (`config`) with SQLite ORM and `.env` secret management (`python-dotenv`).
  - Created modular apps: `accounts`, `products`, `cart`, `orders`.
  - Implemented and migrated all core models:
    - `accounts`: `Profile`, `Address` (6-digit Indian PIN code and 10-digit mobile validators, default address handling).
    - `products`: `Category`, `Product`, `ProductImage`, `ProductVariant` (per-variant size/flavour/weight, price, stock, low-stock threshold).
    - `cart`: `Cart`, `CartItem` (guest session + user support, `unit_price_snapshot`).
    - `orders`: `Order`, `OrderItem` (`price_at_purchase`, `idempotency_key`, COD & Demo Online payment fields).
  - Registered all models in Django Admin (`accounts/admin.py`, `products/admin.py`, `cart/admin.py`, `orders/admin.py`).
  - Implemented account views & forms: registration (hashed passwords, unique email), login, POST-only logout, profile editing, saved address CRUD, and user-isolated order history.
  - Added custom `404.html` and `500.html` templates and accessible base layout (`templates/base.html`, `static/css/main.css`).
  - Wrote and passed 8 automated tests in `accounts/tests.py` (`Ran 8 tests ... OK`).

## Pending
- **Phase 2: Products** — Seed 30+ fitness products across all categories with local licensed images, Indian Rupee (`₹1,29,999`) formatting, browsing/search/filter/sort, and product detail page with variant selection.
- **Phase 3: Cart** — JSON cart endpoints, guest-to-user cart merge on login, stock & price-change checks, cart drawer UI.
- **Phase 4: Orders** — Atomic checkout with conditional stock decrement, idempotency protection, COD & Demo Online Payment (simulate success/failure), confirmation page, and concurrency tests.
- **Phase 5: Design & Animation** — Kinetic dark minimalism polish, `<canvas>` `requestAnimationFrame` living background (cursor lighting, parallax, reduced-motion & hidden-tab pause), micro-interactions, responsive 360px/768px/1024px/1440px verification, and final `README.md`.

## Files Changed / Created
- `.env`, `.env.example`, `.gitignore`, `requirements.txt`, `manage.py`
- `config/settings.py`, `config/urls.py`
- `accounts/models.py`, `accounts/forms.py`, `accounts/views.py`, `accounts/urls.py`, `accounts/admin.py`, `accounts/tests.py`
- `products/models.py`, `products/views.py`, `products/urls.py`, `products/admin.py`
- `cart/models.py`, `cart/admin.py`
- `orders/models.py`, `orders/admin.py`
- `templates/base.html`, `templates/404.html`, `templates/500.html`, `templates/products/home.html`
- `templates/accounts/register.html`, `templates/accounts/login.html`, `templates/accounts/profile.html`
- `static/css/main.css`

## Known Bugs
- None reported in Phase 1.

## How to Run
```powershell
python manage.py migrate
python manage.py runserver
```
Run tests:
```powershell
python manage.py test accounts
```
