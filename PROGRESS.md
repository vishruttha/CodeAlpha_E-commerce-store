# FITA — Build Progress

## Finished
- **Update Phase 1: Data & Rules (Backend)** — Gender separation, neutral product names/purposes, verified reviews & photo upload validation/EXIF stripping/cleanup, updated header links.
- **Update Phase 2: Real Product Photos**
  - Removed all generated cartoon/doodle images (`image_generator.py` deleted).
  - Downloaded, size/width/hash-verified, and visually inspected real Wikimedia Commons photos for 7 products (`whey-protein-isolate-90`, `plant-pea-rice-protein-1-kg`, `tritan-mixer-bottle-with-storage-pod-600ml`, `large-gym-hydration-jug-22l`, `mens-tempo-running-shoes`, `cast-iron-kettlebell-16-kg`, `heavy-pull-up-mobility-band-set`).
  - Documented remaining slots (due to Wikimedia 429 rate limits/search gaps) in `IMAGE_CREDITS.md` and updated `seed_products.py` to read from `media/products/<slug>/`.
  - Added neutral grey product-name placeholders for products without images yet (`product_card.html`, `product_detail.html`, `cart_detail.html`, `main.css`).
  - Full test suite passing.

## Pending
- **Update Phase 3: Interface Fixes** — Hero copy, Sign Up black text, remove "Secure checkout", Account page alignment, review photo JS preview & lightbox.

## Files Changed (Update Phase 2)
- `products/management/commands/seed_products.py`, `products/tests.py`, `IMAGE_CREDITS.md`
- `templates/products/includes/product_card.html`, `templates/products/product_detail.html`, `templates/cart/cart_detail.html`, `static/css/main.css`
- Deleted `products/image_generator.py` and all generated cartoon PNGs.

## Known Bugs
- Wikimedia Commons API returned `429 Too Many Requests` / empty matches for 29 products & gallery slots; fallback download table added in `IMAGE_CREDITS.md`.
