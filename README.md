# FITA — Kinetic Fitness E-Commerce

Full-stack Django 5.2 LTS e-commerce storefront for fitness equipment, supplements, and apparel, built with HTML5, CSS3, and vanilla JavaScript.

## Setup & Run

1. **Create and configure `.env`** (already created for local dev; copy `.env.example` for new environments):
   ```powershell
   copy .env.example .env
   ```
2. **Install dependencies**:
   ```powershell
   pip install -r requirements.txt
   ```
3. **Run database migrations**:
   ```powershell
   python manage.py migrate
   ```
4. **Seed 10 categories & 33 products (with local studio images)**:
   ```powershell
   python manage.py seed_products
   ```
5. **Create an admin superuser (optional, for `/admin/`)**:
   ```powershell
   python manage.py createsuperuser
   ```
6. **Start the development server**:
   ```powershell
   python manage.py runserver
   ```
7. **Run all automated tests**:
   ```powershell
   python manage.py test
   ```

---

## Requirement Checklist

| Requirement | Status | Notes |
|---|---|---|
| HTML5, CSS3, vanilla JS only (no frameworks/animation libs) | **Passed** | Verified in `templates/` and `static/` |
| Django 5.2 LTS backend + SQLite ORM | **Passed** | `Django==5.2.20` in `requirements.txt`, `python manage.py check` clean |
| Kinetic dark minimalism & `<canvas>` living background | **To be checked by me** | Implemented in `static/js/kinetic-bg.js` and `static/css/main.css`; verify visually in browser |
| Micro-interactions (hover lift, cart bump, toast, drawer) | **To be checked by me** | Implemented in `static/css/main.css` & `static/js/cart.js`; verify interactively in browser |
| Responsive product grid (360px, 768px, 1024px, 1440px) & card alignment | **To be checked by me** | CSS grid breakpoints & `object-fit: contain` implemented; verify at all 4 widths in browser |
| 30+ seeded products across all 10 categories with local images & INR (`₹1,29,999`) | **Passed** | 10 categories, 33 products seeded & verified in `products/tests.py` |
| Variants (size/flavour/weight) & low-stock / out-of-stock states | **Passed** | Tested in `products/tests.py` |
| Browsing: home, listing, search, category/price filters, sorting | **Passed** | Tested in `products/tests.py` |
| Product details page: gallery, options, qty, specs, related products | **Passed** | Detail view & template verified; interactive variant switching to be checked in browser |
| Cart: add/update/remove, live subtotal/delivery/total, persistence | **Passed** | Tested in `cart/tests.py` |
| Guest cart merges into user cart on login | **Passed** | Tested in `cart/tests.py` |
| Stock limits & price-change/out-of-stock checkout block | **Passed** | Tested in `cart/tests.py` |
| Accounts: register (hashed passwords), login, logout, profile, saved address, order history | **Passed** | Tested in `accounts/tests.py` |
| Order processing: login required, 6-digit PIN, COD & Demo Online (success/failure) | **Passed** | Tested in `orders/tests.py` |
| Server-side recalculation, atomic conditional stock update, idempotency & last-item race | **Passed** | Tested in `orders/tests.py` |
| Django Admin for products, stock, users, order status | **Passed** | Registered in `admin.py` across all apps |
| Security: CSRF, `.env` secrets, user-isolated orders, custom 404/500 | **Passed** | Verified in `config/settings.py`, `accounts/tests.py`, `orders/tests.py` |
| Automated test suite (22 tests) | **Passed** | `python manage.py test` → `Ran 22 tests ... OK` |
