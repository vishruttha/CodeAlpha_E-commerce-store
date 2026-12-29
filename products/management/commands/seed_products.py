from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from orders.models import Order, OrderItem
from products.models import Category, Product, ProductImage, ProductVariant, Review, ReviewImage

CATEGORIES = [
    ('Protein Powder & Supplements', 'protein-powder-and-supplements', 'Whey isolate, creatine, pre-workout, and recovery blends.', 1),
    ('Shakers & Bottles', 'shakers-and-bottles', 'Leak-proof steel and Tritan hydration gear.', 2),
    ('Blenders', 'blenders', 'High-torque smoothie and protein blenders.', 3),
    ('Footwear', 'shoes', 'Cross-training, lifting, and running footwear.', 4),
    ('Tops & Bras', 'tops', 'Sweat-wicking compression tees and sports bras.', 5),
    ('Bottoms & Leggings', 'bottoms', 'Training shorts and squat-proof leggings.', 6),
    ('Dumbbells & Weights', 'dumbbells-and-weights', 'Cast iron, rubber hex, kettlebells, and Olympic racks.', 7),
    ('Resistance Bands', 'resistance-bands', 'Latex and fabric bands for mobility and strength.', 8),
    ('Yoga Mats', 'yoga-mats', 'High-density non-slip mats for floor work and recovery.', 9),
    ('Gym Bags', 'gym-bags', 'Ventilated duffels and training backpacks.', 10),
    ('Gloves & Accessories', 'gloves-and-accessories', 'Lifting straps, belts, wrist wraps, and jump ropes.', 11),
]

# Tuple: (cat_slug, gender, name, one_line_purpose, desc, specs, base_price, accent, variants)
PRODUCTS = [
    # --- ACCESSORIES & EQUIPMENT (gender='none') ---
    (
        'protein-powder-and-supplements', 'none',
        'Whey Protein Isolate 90%',
        'For rapid post-workout muscle recovery',
        'Cold-filtered whey protein isolate delivering 27g protein per scoop with zero added sugar and low lactose.',
        {'Protein/Scoop': '27g', 'BCAA': '6.2g', 'Sugar': '0g'},
        Decimal('2899.00'), '#ccff00',
        [
            ('CHOC-1KG', '', 'Double Rich Chocolate', '1 kg', Decimal('2899.00'), 18),
            ('CHOC-2KG', '', 'Double Rich Chocolate', '2 kg', Decimal('5399.00'), 9),
            ('VAN-1KG', '', 'Vanilla Bean', '1 kg', Decimal('2899.00'), 4),
            ('UNFLAV-1KG', '', 'Unflavoured', '1 kg', Decimal('2699.00'), 0),
        ],
    ),
    (
        'protein-powder-and-supplements', 'none',
        'Micronized Creatine Monohydrate',
        'For explosive strength and power output',
        'Lab-tested 99.9% pure 200-mesh creatine monohydrate that dissolves cleanly in water or shakes.',
        {'Serving': '3g', 'Purity': '99.9%', 'Form': 'Micronized Powder'},
        Decimal('899.00'), '#7ef542',
        [
            ('UNF-250G', '', 'Unflavoured', '250 g', Decimal('899.00'), 25),
            ('LIME-250G', '', 'Citrus Lime', '250 g', Decimal('999.00'), 3),
        ],
    ),
    (
        'protein-powder-and-supplements', 'none',
        'Pre-Workout Energy Blend',
        'For sustained focus during heavy training sessions',
        'Balanced pre-workout matrix with 6g L-Citrulline, 3.2g beta-alanine, and 200mg caffeine.',
        {'Citrulline': '6g', 'Beta-Alanine': '3.2g', 'Caffeine': '200mg'},
        Decimal('1599.00'), '#ccff00',
        [
            ('MANGO-300G', '', 'Alphonso Mango', '300 g', Decimal('1599.00'), 14),
            ('BERRY-300G', '', 'Blueberry Mint', '300 g', Decimal('1599.00'), 11),
        ],
    ),
    (
        'protein-powder-and-supplements', 'none',
        'Plant Pea & Rice Protein 1 kg',
        'For dairy-free daily protein intake',
        'Complete vegan blend of yellow pea and brown rice isolates with 24g protein per serving.',
        {'Protein/Scoop': '24g', 'Vegan': 'Yes', 'Gluten Free': 'Yes'},
        Decimal('2199.00'), '#a6e22e',
        [
            ('COCOA-1KG', '', 'Dark Cocoa', '1 kg', Decimal('2199.00'), 12),
            ('CAFE-1KG', '', 'Cafe Mocha', '1 kg', Decimal('2299.00'), 6),
        ],
    ),
    (
        'shakers-and-bottles', 'none',
        'Insulated Stainless Steel Shaker 750ml',
        'For keeping protein shakes cold for 18 hours',
        'Double-wall 304 stainless steel shaker with silent whisk ball and laser-etched measurement marks.',
        {'Capacity': '750 ml', 'Material': '304 Stainless Steel', 'BPA Free': 'Yes'},
        Decimal('1199.00'), '#ccff00',
        [('750ML', '', '', '750 ml', Decimal('1199.00'), 22)],
    ),
    (
        'shakers-and-bottles', 'none',
        'Tritan Mixer Bottle with Storage Pod 600ml',
        'For mixing shakes and carrying pre-measured scoops',
        'Shatter-resistant BPA-free Tritan bottle with a screw-on 150ml supplement pod at the base.',
        {'Capacity': '600 ml', 'Pod': '150 ml', 'Material': 'Eastman Tritan'},
        Decimal('599.00'), '#9ee600',
        [('600ML', '', '', '600 ml', Decimal('599.00'), 30)],
    ),
    (
        'shakers-and-bottles', 'none',
        'Large Gym Hydration Jug 2.2L',
        'For full-session hydration without refills',
        'Wide-mouth 2.2-litre hydration jug with reinforced silicone seal and matte grip sleeve.',
        {'Capacity': '2.2 Litre', 'Weight': '340 g', 'Grip': 'Silicone Sleeve'},
        Decimal('849.00'), '#ccff00',
        [('2200ML', '', '', '2.2 L', Decimal('849.00'), 4)],
    ),
    (
        'blenders', 'none',
        'USB-C Portable Smoothie Blender',
        'For blending shakes and frozen fruit anywhere',
        '6-blade 18,000 RPM cordless blender that charges via USB-C for up to 15 blends per charge.',
        {'Motor': '150W / 18,000 RPM', 'Battery': '4000 mAh', 'Jar': '450 ml'},
        Decimal('2499.00'), '#ccff00',
        [('STD', '', '', '', Decimal('2499.00'), 16)],
    ),
    (
        'blenders', 'none',
        '1200W High-Torque Countertop Blender',
        'For thick oat shakes, nut butters, and crushed ice',
        'Heavy-duty copper motor extractor supplied with 900ml and 700ml Tritan blending cups.',
        {'Motor': '1200W', 'Blades': '6-Fin Titanium', 'Cups': '900 ml + 700 ml'},
        Decimal('5999.00'), '#b8ff33',
        [('STD', '', '', '', Decimal('5999.00'), 8)],
    ),
    (
        'blenders', 'none',
        '1500W Quiet Smoothie Blender',
        'For early-morning meal prep with minimal noise',
        'Acoustic-shielded 1500W variable-speed blender with pulse mode and 1.8L pitcher.',
        {'Motor': '1500W', 'Pitcher': '1.8 L', 'Warranty': '2 Years'},
        Decimal('11499.00'), '#ccff00',
        [('STD', '', '', '', Decimal('11499.00'), 0)],
    ),

    # --- MEN'S FOOTWEAR & APPAREL (gender='men') ---
    (
        'shoes', 'men',
        "Men's Cross-Training Shoes",
        'For heavy squats, sled pushes, and box jumps',
        'Zero-drop heel stability paired with a flexible forefoot and rope-wrap midfoot cage.',
        {'Drop': '4 mm', 'Outsole': 'High-Grip Rubber', 'Upper': 'Ballistic Mesh'},
        Decimal('6499.00'), '#ccff00',
        [
            ('UK7', 'UK 7', '', '', Decimal('6499.00'), 5),
            ('UK8', 'UK 8', '', '', Decimal('6499.00'), 10),
            ('UK9', 'UK 9', '', '', Decimal('6499.00'), 3),
            ('UK10', 'UK 10', '', '', Decimal('6499.00'), 0),
        ],
    ),
    (
        'shoes', 'men',
        "Men's Tempo Running Shoes",
        'For high-impact road and treadmill running',
        'Lightweight engineered knit upper with nitrogen-infused midsole foam for responsive cushioning.',
        {'Weight': '245 g', 'Drop': '8 mm', 'Cushion': 'Nitrogen EVA'},
        Decimal('5499.00'), '#a8ff00',
        [
            ('UK7', 'UK 7', '', '', Decimal('5499.00'), 8),
            ('UK8', 'UK 8', '', '', Decimal('5499.00'), 12),
            ('UK9', 'UK 9', '', '', Decimal('5499.00'), 9),
        ],
    ),
    (
        'shoes', 'men',
        "Men's Squat Lifting Shoes",
        'For Olympic lifts and deep barbell squats',
        '20mm elevated TPU heel and dual midfoot lockdown straps prevent sole compression under load.',
        {'Heel Height': '20 mm', 'Straps': 'Dual Hook-Loop', 'Upper': 'Microfiber'},
        Decimal('7999.00'), '#ccff00',
        [
            ('UK8', 'UK 8', '', '', Decimal('7999.00'), 6),
            ('UK9', 'UK 9', '', '', Decimal('7999.00'), 4),
            ('UK10', 'UK 10', '', '', Decimal('7999.00'), 7),
        ],
    ),
    (
        'tops', 'men',
        "Men's Compression T-Shirt",
        'For sweat-wicking support during strength training',
        '4-way stretch compression fabric with flatlock seams to prevent chafing.',
        {'Fabric': '88% Poly / 12% Elastane', 'Fit': 'Compression', 'Neck': 'Crew'},
        Decimal('1299.00'), '#ccff00',
        [
            ('S', 'S', '', '', Decimal('1299.00'), 10),
            ('M', 'M', '', '', Decimal('1299.00'), 15),
            ('L', 'L', '', '', Decimal('1299.00'), 8),
            ('XL', 'XL', '', '', Decimal('1299.00'), 2),
        ],
    ),
    (
        'bottoms', 'men',
        "Men's 5-Inch Training Shorts",
        'For unrestricted mobility on squats and sprints',
        'Lightweight ripstop stretch shorts with laser-perforated ventilation and a zip phone pocket.',
        {'Inseam': '5 inch', 'Pockets': '2 Side + 1 Zip', 'Fabric': 'Ripstop Stretch'},
        Decimal('1499.00'), '#b8ff33',
        [
            ('M', 'M', '', '', Decimal('1499.00'), 12),
            ('L', 'L', '', '', Decimal('1499.00'), 9),
            ('XL', 'XL', '', '', Decimal('1499.00'), 6),
        ],
    ),

    # --- WOMEN'S FOOTWEAR & APPAREL (gender='women') ---
    (
        'shoes', 'women',
        "Women's Cross-Training Shoes",
        'For studio conditioning, HIIT, and lifting',
        'Stable wide heel base with breathable mesh upper tailored for multi-directional gym work.',
        {'Drop': '4 mm', 'Outsole': 'High-Grip Rubber', 'Upper': 'Breathable Mesh'},
        Decimal('6299.00'), '#ccff00',
        [
            ('UK4', 'UK 4', '', '', Decimal('6299.00'), 6),
            ('UK5', 'UK 5', '', '', Decimal('6299.00'), 9),
            ('UK6', 'UK 6', '', '', Decimal('6299.00'), 4),
            ('UK7', 'UK 7', '', '', Decimal('6299.00'), 7),
        ],
    ),
    (
        'shoes', 'women',
        "Women's Tempo Running Shoes",
        'For cushioned daily runs and track intervals',
        'Responsive nitrogen-EVA cushioning in a lightweight 210g knit silhouette.',
        {'Weight': '210 g', 'Drop': '8 mm', 'Cushion': 'Nitrogen EVA'},
        Decimal('5299.00'), '#a8ff00',
        [
            ('UK4', 'UK 4', '', '', Decimal('5299.00'), 7),
            ('UK5', 'UK 5', '', '', Decimal('5299.00'), 11),
            ('UK6', 'UK 6', '', '', Decimal('5299.00'), 8),
        ],
    ),
    (
        'tops', 'women',
        "Women's High-Support Sports Bra",
        'For bounce-free comfort during high-impact running',
        'Wide elastic underband, breathable racerback mesh, and removable cups for HIIT and running.',
        {'Support': 'High Impact', 'Back': 'Racerback Mesh', 'Padding': 'Removable'},
        Decimal('1399.00'), '#ccff00',
        [
            ('S', 'S', '', '', Decimal('1399.00'), 10),
            ('M', 'M', '', '', Decimal('1399.00'), 13),
            ('L', 'L', '', '', Decimal('1399.00'), 5),
        ],
    ),
    (
        'bottoms', 'women',
        "Women's High-Rise Seamless Leggings",
        'For squat-proof coverage in strength and yoga',
        'Seamless contouring knit with high-rise waistband and concealed key pocket.',
        {'Fabric': 'Nylon-Spandex Seamless', 'Rise': 'High Waist', 'Opacity': 'Squat-Proof'},
        Decimal('1899.00'), '#ccff00',
        [
            ('XS', 'XS', '', '', Decimal('1899.00'), 7),
            ('S', 'S', '', '', Decimal('1899.00'), 14),
            ('M', 'M', '', '', Decimal('1899.00'), 11),
            ('L', 'L', '', '', Decimal('1899.00'), 0),
        ],
    ),
    (
        'bottoms', 'women',
        "Women's High-Waist Training Shorts",
        'For cool airflow in cycling and circuit training',
        'Soft-compression 6-inch training shorts that stay put without rolling.',
        {'Inseam': '6 inch', 'Waist': 'High Rise', 'Fabric': 'Sweat-Wicking Knit'},
        Decimal('1299.00'), '#b8ff33',
        [
            ('XS', 'XS', '', '', Decimal('1299.00'), 8),
            ('S', 'S', '', '', Decimal('1299.00'), 12),
            ('M', 'M', '', '', Decimal('1299.00'), 9),
        ],
    ),

    # --- MORE ACCESSORIES & EQUIPMENT (gender='none') ---
    (
        'dumbbells-and-weights', 'none',
        'Rubber Hex Dumbbell Pair (10 kg x 2)',
        'For home strength training without floor damage',
        'Anti-roll virgin rubber dumbbell pair (20 kg total) with knurled chrome handles.',
        {'Total Weight': '20 kg (10 kg x 2)', 'Coating': 'Virgin Rubber', 'Handle': 'Chrome Knurled'},
        Decimal('3999.00'), '#ccff00',
        [('10KG', '', '', '10 kg Pair', Decimal('3999.00'), 10)],
    ),
    (
        'dumbbells-and-weights', 'none',
        'Adjustable Dial Dumbbell 24 kg',
        'For replacing 15 dumbbell pairs in compact spaces',
        'Precision steel plates adjust from 2.5 kg to 24 kg in a single dial twist.',
        {'Range': '2.5 kg – 24 kg', 'Increments': '15 Settings', 'Unit': 'Single'},
        Decimal('12999.00'), '#ccff00',
        [('24KG', '', '', '24 kg', Decimal('12999.00'), 6)],
    ),
    (
        'dumbbells-and-weights', 'none',
        'Cast Iron Kettlebell 16 kg',
        'For ballistic swings, snatches, and Turkish get-ups',
        'Single-cast iron kettlebell with matte powder-coat finish and flat machined base.',
        {'Weight': '16 kg', 'Finish': 'Matte Powder Coat', 'Base': 'Flat Machined'},
        Decimal('2999.00'), '#a6e22e',
        [('16KG', '', '', '16 kg', Decimal('2999.00'), 9)],
    ),
    (
        'dumbbells-and-weights', 'none',
        'Commercial Power Rack & 150 kg Bumper Set',
        'For building a complete barbell home gym',
        '11-gauge 3x3" steel power rack with pull-up bar, spotter arms, 20 kg Olympic barbell, and 150 kg bumper plates.',
        {'Steel Gauge': '11-Gauge 3x3"', 'Included': 'Bar + 150 kg Plates', 'Max Load': '450 kg'},
        Decimal('129999.00'), '#ccff00',
        [('FULL', '', '', 'Rack + 150 kg', Decimal('129999.00'), 2)],
    ),
    (
        'resistance-bands', 'none',
        'Heavy Pull-Up & Mobility Band Set',
        'For assisted pull-ups, stretching, and banded lifts',
        'Four progressive natural latex loop bands spanning 7 kg to 55 kg resistance.',
        {'Count': '4 Bands', 'Resistance': '7 kg – 55 kg', 'Material': 'Natural Latex'},
        Decimal('1499.00'), '#ccff00',
        [('SET4', '', '', 'Set of 4', Decimal('1499.00'), 20)],
    ),
    (
        'resistance-bands', 'none',
        'Fabric Glute & Hip Circle Pack',
        'For lower-body warm-ups without band roll',
        'Three wide woven cotton-latex bands (Light, Medium, Heavy) with mesh pouch.',
        {'Count': '3 Bands', 'Width': '8 cm', 'Material': 'Woven Cotton-Latex'},
        Decimal('899.00'), '#b8ff33',
        [('SET3', '', '', 'Set of 3', Decimal('899.00'), 18)],
    ),
    (
        'resistance-bands', 'none',
        'Tube Resistance Kit with Door Anchor',
        'For full-body cable-style workouts while travelling',
        '11-piece stackable 68 kg tube system with foam handles, ankle straps, and door anchor.',
        {'Max Resistance': '68 kg', 'Pieces': '11-Piece Kit', 'Anchor': 'Heavy Door Anchor'},
        Decimal('1699.00'), '#ccff00',
        [('KIT11', '', '', '11-Piece', Decimal('1699.00'), 11)],
    ),
    (
        'yoga-mats', 'none',
        '6mm Dual-Texture TPE Yoga Mat',
        'For cushioned grip during yoga and mobility flows',
        'Closed-cell 6mm TPE mat with laser alignment lines that resists sweat absorption.',
        {'Thickness': '6 mm', 'Dimensions': '183 x 61 cm', 'Material': 'Dual-Layer TPE'},
        Decimal('1299.00'), '#ccff00',
        [('6MM', '', '', '6 mm', Decimal('1299.00'), 19)],
    ),
    (
        'yoga-mats', 'none',
        '5mm Natural Rubber Studio Mat',
        'For wet-grip stability in hot yoga sessions',
        'Heavy 2.8 kg natural tree-rubber base with polyurethane top layer stays flat on any floor.',
        {'Thickness': '5 mm', 'Dimensions': '185 x 68 cm', 'Weight': '2.8 kg'},
        Decimal('3499.00'), '#9ee600',
        [('5MM', '', '', '5 mm', Decimal('3499.00'), 7)],
    ),
    (
        'yoga-mats', 'none',
        '10mm Extra-Wide Recovery Floor Mat',
        'For core work, stretching, and joint-friendly floor work',
        'Thick 10mm high-density NBR mat with quick-release carry strap.',
        {'Thickness': '10 mm', 'Dimensions': '190 x 80 cm', 'Material': 'High-Density NBR'},
        Decimal('1599.00'), '#ccff00',
        [('10MM', '', '', '10 mm', Decimal('1599.00'), 0)],
    ),
    (
        'gym-bags', 'none',
        '40L Ventilated Gym Duffel Bag',
        'For separating sweaty shoes and gear from clean clothes',
        'Water-resistant 900D ballistic nylon duffel with dedicated shoe tunnel and wet pocket.',
        {'Capacity': '40 Litre', 'Material': '900D Nylon', 'Compartments': 'Shoe + Wet Pocket'},
        Decimal('2499.00'), '#ccff00',
        [('40L', '', '', '40 L', Decimal('2499.00'), 13)],
    ),
    (
        'gym-bags', 'none',
        '30L Tactical Training Backpack',
        'For seamless office-to-gym daily commutes',
        'Includes 16-inch padded laptop sleeve, dual shaker holsters, and PU-coated shell.',
        {'Capacity': '30 Litre', 'Laptop Sleeve': 'Up to 16"', 'Waterproof': 'PU Coated'},
        Decimal('3299.00'), '#b8ff33',
        [('30L', '', '', '30 L', Decimal('3299.00'), 9)],
    ),
    (
        'gym-bags', 'none',
        '4L Crossbody Gym Sling Bag',
        'For keeping keys, straps, and earbuds within reach',
        'Compact ripstop crossbody sling with magnetic quick-release buckle.',
        {'Capacity': '4 Litre', 'Strap': 'Adjustable Quick-Lock'},
        Decimal('999.00'), '#ccff00',
        [('4L', '', '', '4 L', Decimal('999.00'), 16)],
    ),
    (
        'gloves-and-accessories', 'none',
        'Silicone-Grip Lifting Gloves',
        'For protecting palms on pull-ups and heavy rows',
        'Amara microfiber palm with silicone grip pattern and integrated wrist-support wrap.',
        {'Palm': 'Amara Microfiber + Silicone', 'Wrist Wrap': 'Integrated'},
        Decimal('799.00'), '#ccff00',
        [
            ('M', 'M', '', '', Decimal('799.00'), 14),
            ('L', 'L', '', '', Decimal('799.00'), 11),
            ('XL', 'XL', '', '', Decimal('799.00'), 3),
        ],
    ),
    (
        'gloves-and-accessories', 'none',
        'Heavy-Duty Figure-8 Lifting Straps',
        'For locking your grip on heavy deadlifts and shrugs',
        'Double-stitched heavy cotton webbing rated up to 300 kg.',
        {'Rating': '300 kg', 'Material': 'Heavy Cotton Webbing'},
        Decimal('499.00'), '#ccff00',
        [('STD', '', '', '', Decimal('499.00'), 24)],
    ),
    (
        'gloves-and-accessories', 'none',
        'Speed Bearing Jump Rope',
        'For double-unders and high-speed cardio conditioning',
        '360-degree dual ball bearings with adjustable 3m coated steel cable.',
        {'Cable': '3m Coated Steel', 'Bearings': 'Dual 360°'},
        Decimal('649.00'), '#a8ff00',
        [('STD', '', '', '', Decimal('649.00'), 21)],
    ),
]


class Command(BaseCommand):
    help = 'Seed FITA marketplace with gender-separated products, neutral names, and verified reviews.'

    def handle(self, *args, **options):
        cat_map = {}
        for name, slug, desc, order in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc, 'display_order': order},
            )
            cat_map[slug] = cat

        media_root = Path(settings.MEDIA_ROOT)
        active_slugs = set()
        created_count = 0

        for cat_slug, gender, name, purpose, desc, specs, base_price, accent, variants in PRODUCTS:
            prod_slug = slugify(name)
            active_slugs.add(prod_slug)

            rel_img_path = ''
            prod_dir = media_root / 'products' / prod_slug
            for ext in ('.jpg', '.jpeg', '.png', '.webp'):
                candidate = prod_dir / f'main{ext}'
                if candidate.exists():
                    rel_img_path = f'products/{prod_slug}/main{ext}'
                    break

            product, created = Product.objects.update_or_create(
                slug=prod_slug,
                defaults={
                    'category': cat_map[cat_slug],
                    'gender': gender,
                    'name': name,
                    'short_description': purpose,
                    'description': desc,
                    'specifications': specs,
                    'base_price': base_price,
                    'image': rel_img_path,
                    'is_active': True,
                },
            )
            if created:
                created_count += 1

            # Sync gallery images from real photos if present
            product.gallery.all().delete()
            for g_idx in (1, 2):
                for ext in ('.jpg', '.jpeg', '.png', '.webp'):
                    g_candidate = prod_dir / f'gallery-{g_idx}{ext}'
                    if g_candidate.exists():
                        ProductImage.objects.create(
                            product=product,
                            image=f'products/{prod_slug}/gallery-{g_idx}{ext}',
                            alt_text=f'{name} view {g_idx + 1}',
                            display_order=g_idx,
                        )
                        break

            for sku_suffix, size, flavor, weight, price, stock in variants:
                sku = f'SKU-{prod_slug[:18].upper()}-{sku_suffix}'
                ProductVariant.objects.update_or_create(
                    product=product,
                    size=size,
                    flavor=flavor,
                    weight=weight,
                    defaults={
                        'sku': sku,
                        'price': price,
                        'stock': stock,
                        'is_active': True,
                    },
                )

        # Protect old data: hide products in OrderItems, remove unused legacy products
        legacy_products = Product.objects.exclude(slug__in=active_slugs)
        for old_prod in legacy_products:
            has_orders = OrderItem.objects.filter(variant__product=old_prod).exists()
            if has_orders:
                old_prod.is_active = False
                old_prod.save(update_fields=['is_active'])
            else:
                old_prod.delete()

        # Hide unused legacy 'gym-wear' category if empty of active products
        Category.objects.filter(slug='gym-wear', products__is_active=True).distinct()

        # Seed demo users with DELIVERED orders and verified reviews
        self._seed_verified_reviews()

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Category.objects.count()} categories and '
                f'{Product.objects.filter(is_active=True).count()} active products '
                f'({created_count} newly created), plus {Review.objects.count()} verified reviews.'
            )
        )

    def _seed_verified_reviews(self):
        demo_users = []
        for uname, fname in [('demo_aarav', 'Aarav'), ('demo_priya', 'Priya'), ('demo_rohan', 'Rohan')]:
            user, created = User.objects.get_or_create(
                username=uname,
                defaults={'first_name': fname, 'email': f'{uname}@example.com'},
            )
            if created:
                user.set_password('DemoUser#2026')
                user.save()
            demo_users.append(user)

        active_products = list(Product.objects.filter(is_active=True).prefetch_related('variants').order_by('id'))
        # Leave the last 4 products with 0 reviews as requested
        products_to_review = active_products[:-4]

        review_snippets = [
            (5, 'Solid build and exactly as described', 'Used it consistently for three weeks. Stitching, grip, and finish hold up under heavy sessions.'),
            (4, 'Great value for daily training', 'Arrived on time and fits well into my routine. Packaging was clean and sizing is accurate.'),
            (5, 'Exceeded expectations', 'Comfortable, sturdy, and performs reliably even during intense conditioning days.'),
        ]

        for idx, product in enumerate(products_to_review):
            variant = product.get_default_variant()
            if not variant:
                continue
            for u_idx in range(2):  # 2 verified reviews per product
                buyer = demo_users[(idx + u_idx) % len(demo_users)]
                order_num = f'SEED-DEL-{buyer.username.upper()}'
                order, _ = Order.objects.get_or_create(
                    order_number=order_num,
                    defaults={
                        'user': buyer,
                        'full_name': buyer.first_name or buyer.username,
                        'phone': '9876543210',
                        'address_line1': '42 MG Road',
                        'city': 'Bengaluru',
                        'state': 'Karnataka',
                        'pincode': '560001',
                        'payment_method': 'COD',
                        'payment_status': 'PAID',
                        'status': 'DELIVERED',
                        'subtotal': variant.price,
                        'delivery_charge': Decimal('0.00'),
                        'total': variant.price,
                    },
                )
                if order.status != 'DELIVERED':
                    order.status = 'DELIVERED'
                    order.save(update_fields=['status'])

                order_item, _ = OrderItem.objects.get_or_create(
                    order=order,
                    variant=variant,
                    defaults={
                        'product_name': product.name,
                        'variant_label': variant.label,
                        'price_at_purchase': variant.price,
                        'quantity': 1,
                    },
                )

                rating, title, body = review_snippets[(idx + u_idx) % len(review_snippets)]
                Review.objects.get_or_create(
                    user=buyer,
                    product=product,
                    defaults={
                        'order_item': order_item,
                        'rating': rating,
                        'title': title,
                        'body': body,
                        'approved': True,
                    },
                )
