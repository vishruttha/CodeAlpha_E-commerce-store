from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from products.image_generator import generate_product_image
from products.models import Category, Product, ProductImage, ProductVariant

CATEGORIES = [
    ('Protein Powder & Supplements', 'protein-powder-and-supplements', 'Whey isolate, creatine, pre-workout, and recovery blends.', 1),
    ('Shakers & Bottles', 'shakers-and-bottles', 'Leak-proof steel and Tritan hydration gear.', 2),
    ('Blenders', 'blenders', 'High-torque smoothie and protein blenders.', 3),
    ('Shoes', 'shoes', 'Cross-training, lifting, and running footwear.', 4),
    ('Gym Wear (Men & Women)', 'gym-wear', 'Sweat-wicking compression and training apparel.', 5),
    ('Dumbbells & Weights', 'dumbbells-and-weights', 'Cast iron, rubber hex, kettlebells, and Olympic racks.', 6),
    ('Resistance Bands', 'resistance-bands', 'Latex and fabric bands for mobility and strength.', 7),
    ('Yoga Mats', 'yoga-mats', 'High-density non-slip mats for floor work and recovery.', 8),
    ('Gym Bags', 'gym-bags', 'Ventilated duffels and tactical training backpacks.', 9),
    ('Gloves & Accessories', 'gloves-and-accessories', 'Lifting straps, belts, wrist wraps, and chalk.', 10),
]

# Each product tuple: (cat_slug, name, short_desc, desc, specs, base_price, accent, variants)
# variants: list of (sku_suffix, size, flavor, weight, price, stock)
PRODUCTS = [
    # 1. Protein Powder & Supplements (4 products)
    (
        'protein-powder-and-supplements',
        'FITA Gold Whey Isolate 90%',
        '27g ultra-filtered whey isolate per scoop with digestive enzymes.',
        'Cold-filtered whey protein isolate engineered for rapid muscle protein synthesis with zero added sugar and low lactose.',
        {'Protein/Scoop': '27g', 'BCAA': '6.2g', 'Sugar': '0g', 'Origin': 'India'},
        Decimal('2899.00'),
        '#ccff00',
        [
            ('CHOC-1KG', '', 'Double Rich Chocolate', '1 kg', Decimal('2899.00'), 18),
            ('CHOC-2KG', '', 'Double Rich Chocolate', '2 kg', Decimal('5399.00'), 9),
            ('VAN-1KG', '', 'Vanilla Bean', '1 kg', Decimal('2899.00'), 4),  # low stock
            ('UNFLAV-1KG', '', 'Unflavoured', '1 kg', Decimal('2699.00'), 0),  # out of stock
        ],
    ),
    (
        'protein-powder-and-supplements',
        'FITA Micronized Creatine Monohydrate',
        '200-mesh pure creatine for explosive strength and power output.',
        'Lab-tested 99.9% pure micronized creatine monohydrate that dissolves cleanly without grit.',
        {'Serving': '3g', 'Purity': '99.9%', 'Form': 'Micronized Powder'},
        Decimal('899.00'),
        '#7ef542',
        [
            ('UNF-250G', '', 'Unflavoured', '250 g', Decimal('899.00'), 25),
            ('LIME-250G', '', 'Electric Lime', '250 g', Decimal('999.00'), 3),  # low stock
        ],
    ),
    (
        'protein-powder-and-supplements',
        'FITA Nitro Pre-Workout Surge',
        '6g L-Citrulline + 200mg caffeine for sustained training focus.',
        'Balanced pre-workout matrix formulated for clean blood flow, endurance, and zero crash.',
        {'Citrulline': '6g', 'Beta-Alanine': '3.2g', 'Caffeine': '200mg'},
        Decimal('1599.00'),
        '#ccff00',
        [
            ('MANGO-300G', '', 'Alphonso Mango', '300 g', Decimal('1599.00'), 14),
            ('BERRY-300G', '', 'Blueberry Mint', '300 g', Decimal('1599.00'), 11),
        ],
    ),
    (
        'protein-powder-and-supplements',
        'FITA Plant Pea & Rice Protein',
        '24g complete vegan protein with smooth cocoa finish.',
        'Dairy-free blend of yellow pea and brown rice isolates with complete essential amino profile.',
        {'Protein/Scoop': '24g', 'Vegan': 'Yes', 'Gluten Free': 'Yes'},
        Decimal('2199.00'),
        '#a6e22e',
        [
            ('COCOA-1KG', '', 'Dark Cocoa', '1 kg', Decimal('2199.00'), 12),
            ('CAFE-1KG', '', 'Cafe Mocha', '1 kg', Decimal('2299.00'), 6),
        ],
    ),

    # 2. Shakers & Bottles (3 products)
    (
        'shakers-and-bottles',
        'FITA AeroSteel Insulated Shaker 750ml',
        'Double-wall 304 stainless steel shaker with silent whisk ball.',
        'Keeps shakes ice-cold for 18 hours. Features an ergonomic carry loop and laser-etched measurement marks.',
        {'Capacity': '750 ml', 'Material': '304 Stainless Steel', 'BPA Free': 'Yes'},
        Decimal('1199.00'),
        '#ccff00',
        [('750ML', '', '', '750 ml', Decimal('1199.00'), 22)],
    ),
    (
        'shakers-and-bottles',
        'FITA Tritan Pro Mixer Bottle 600ml',
        'Shatter-resistant BPA-free Tritan bottle with base storage.',
        'Includes a screw-on 150ml supplement pod at the base and leak-proof flip cap.',
        {'Capacity': '600 ml', 'Pod': '150 ml', 'Material': 'Eastman Tritan'},
        Decimal('599.00'),
        '#9ee600',
        [('600ML', '', '', '600 ml', Decimal('599.00'), 30)],
    ),
    (
        'shakers-and-bottles',
        'FITA Titan Hydration Jug 2.2L',
        'Full-day gym hydration jug with matte grip sleeve.',
        'Built for long hypertrophy sessions with a wide ice-cube mouth and reinforced silicone seal.',
        {'Capacity': '2.2 Litre', 'Weight': '340 g', 'Grip': 'Silicone Sleeve'},
        Decimal('849.00'),
        '#ccff00',
        [('2200ML', '', '', '2.2 L', Decimal('849.00'), 4)],  # low stock
    ),

    # 3. Blenders (3 products)
    (
        'blenders',
        'FITA Pulse USB-C Portable Blender',
        '6-blade 18,000 RPM cordless blender for shakes on the go.',
        'Crushes ice and frozen berries in 30 seconds. Charges via USB-C for up to 15 blends per charge.',
        {'Motor': '150W / 18,000 RPM', 'Battery': '4000 mAh', 'Jar': '450 ml'},
        Decimal('2499.00'),
        '#ccff00',
        [('STD', '', '', '', Decimal('2499.00'), 16)],
    ),
    (
        'blenders',
        'FITA Apex 1200W Nutri-Blender',
        'Heavy-duty countertop extractor with twin Tritan cups.',
        'High-torque copper motor built for thick peanut-butter oats, ice, and green smoothies.',
        {'Motor': '1200W', 'Blades': '6-Fin Titanium', 'Cups': '900 ml + 700 ml'},
        Decimal('5999.00'),
        '#b8ff33',
        [('STD', '', '', '', Decimal('5999.00'), 8)],
    ),
    (
        'blenders',
        'FITA Studio Quiet Smoothie Pro 1500W',
        'Acoustic-shielded 1500W commercial-grade smoothie blender.',
        'Variable speed dial with pulse mode and sound-dampening enclosure for early-morning prep.',
        {'Motor': '1500W', 'Pitcher': '1.8 L', 'Warranty': '2 Years'},
        Decimal('11499.00'),
        '#ccff00',
        [('STD', '', '', '', Decimal('11499.00'), 0)],  # out of stock
    ),

    # 4. Shoes (3 products - size tracked)
    (
        'shoes',
        'FITA MetCon Carbon Trainer',
        'Zero-drop heel stability with responsive forefoot flex.',
        'Engineered for heavy squats, sled pushes, and box jumps with a reinforced rope-wrap midfoot.',
        {'Drop': '4 mm', 'Outsole': 'High-Grip Rubber', 'Upper': 'Ballistic Mesh'},
        Decimal('6499.00'),
        '#ccff00',
        [
            ('UK7', 'UK 7', '', '', Decimal('6499.00'), 5),
            ('UK8', 'UK 8', '', '', Decimal('6499.00'), 10),
            ('UK9', 'UK 9', '', '', Decimal('6499.00'), 3),  # low stock
            ('UK10', 'UK 10', '', '', Decimal('6499.00'), 0),  # out of stock
        ],
    ),
    (
        'shoes',
        'FITA Velocity Tempo Runner',
        'Nitrogen-infused foam midsole for 5K to half-marathon pace.',
        'Lightweight engineered knit upper with high-energy return cushioning for road and treadmill miles.',
        {'Weight': '235 g', 'Drop': '8 mm', 'Cushion': 'Nitrogen EVA'},
        Decimal('5499.00'),
        '#a8ff00',
        [
            ('UK7', 'UK 7', '', '', Decimal('5499.00'), 8),
            ('UK8', 'UK 8', '', '', Decimal('5499.00'), 12),
            ('UK9', 'UK 9', '', '', Decimal('5499.00'), 9),
        ],
    ),
    (
        'shoes',
        'FITA IronBase Squat Lifter',
        '20mm elevated TPU heel and dual midfoot lockdown straps.',
        'Built specifically for Olympic lifts and deep barbell squats with zero sole compression.',
        {'Heel Height': '20 mm', 'Straps': 'Dual Hook-Loop', 'Upper': 'Microfiber'},
        Decimal('7999.00'),
        '#ccff00',
        [
            ('UK8', 'UK 8', '', '', Decimal('7999.00'), 6),
            ('UK9', 'UK 9', '', '', Decimal('7999.00'), 4),
            ('UK10', 'UK 10', '', '', Decimal('7999.00'), 7),
        ],
    ),

    # 5. Gym Wear (Men & Women) (4 products - size tracked)
    (
        'gym-wear',
        "FITA Men's Kinetic Compression Tee",
        '4-way stretch sweat-wicking fabric with flatlock seams.',
        'Sculpted athletic cut that regulates heat during intense hypertrophy and conditioning blocks.',
        {'Fabric': '88% Poly / 12% Elastane', 'Fit': 'Compression', 'Gender': 'Men'},
        Decimal('1299.00'),
        '#ccff00',
        [
            ('S', 'S', '', '', Decimal('1299.00'), 10),
            ('M', 'M', '', '', Decimal('1299.00'), 15),
            ('L', 'L', '', '', Decimal('1299.00'), 8),
            ('XL', 'XL', '', '', Decimal('1299.00'), 2),  # low stock
        ],
    ),
    (
        'gym-wear',
        "FITA Women's Sculpt Seamless Leggings",
        'High-rise squat-proof knit with concealed waistband pocket.',
        'Seamless contouring panels provide locked-in support through squats, lunges, and pilates.',
        {'Fabric': 'Nylon-Spandex Seamless', 'Rise': 'High Waist', 'Gender': 'Women'},
        Decimal('1899.00'),
        '#ccff00',
        [
            ('XS', 'XS', '', '', Decimal('1899.00'), 7),
            ('S', 'S', '', '', Decimal('1899.00'), 14),
            ('M', 'M', '', '', Decimal('1899.00'), 11),
            ('L', 'L', '', '', Decimal('1899.00'), 0),  # out of stock
        ],
    ),
    (
        'gym-wear',
        "FITA Men's 5-Inch Tech Training Shorts",
        'Laser-perforated ventilation with zip phone pocket.',
        'Lightweight ripstop stretch shorts with split hem for unrestricted squat and sprint mobility.',
        {'Inseam': '5 inch', 'Pockets': '2 Side + 1 Zip', 'Gender': 'Men'},
        Decimal('1499.00'),
        '#b8ff33',
        [
            ('M', 'M', '', '', Decimal('1499.00'), 12),
            ('L', 'L', '', '', Decimal('1499.00'), 9),
            ('XL', 'XL', '', '', Decimal('1499.00'), 6),
        ],
    ),
    (
        'gym-wear',
        "FITA Women's Velocity Sports Bra",
        'High-impact breathable mesh back with removable pads.',
        'Wide elastic underband delivers bounce-free comfort for HIIT, running, and box jumps.',
        {'Support': 'High Impact', 'Back': 'Racerback Mesh', 'Gender': 'Women'},
        Decimal('1399.00'),
        '#ccff00',
        [
            ('S', 'S', '', '', Decimal('1399.00'), 10),
            ('M', 'M', '', '', Decimal('1399.00'), 13),
            ('L', 'L', '', '', Decimal('1399.00'), 5),
        ],
    ),

    # 6. Dumbbells & Weights (4 products)
    (
        'dumbbells-and-weights',
        'FITA Rubber Hex Dumbbell Pair (10 kg x 2)',
        'Anti-roll virgin rubber heads with knurled chrome handles.',
        'Commercial-grade 20 kg total dumbbell pair designed to protect home floors and reduce noise.',
        {'Total Weight': '20 kg (10 kg x 2)', 'Coating': 'Virgin Rubber', 'Handle': 'Chrome Knurled'},
        Decimal('3999.00'),
        '#ccff00',
        [('10KG', '', '', '10 kg Pair', Decimal('3999.00'), 10)],
    ),
    (
        'dumbbells-and-weights',
        'FITA QuickDial Adjustable Dumbbell 24 kg',
        'Replaces 15 dumbbell pairs from 2.5 kg to 24 kg in 1 twist.',
        'Compact precision steel plates with safety locking cradle for space-efficient home strength training.',
        {'Range': '2.5 kg – 24 kg', 'Increments': '15 Settings', 'Unit': 'Single'},
        Decimal('12999.00'),
        '#ccff00',
        [('24KG', '', '', '24 kg', Decimal('12999.00'), 6)],
    ),
    (
        'dumbbells-and-weights',
        'FITA Cast Iron Competition Kettlebell 16 kg',
        'Powder-coated matte finish with wide smooth-grip handle.',
        'Single-cast iron kettlebell balanced for swings, Turkish get-ups, and snatches.',
        {'Weight': '16 kg', 'Finish': 'Matte Powder Coat', 'Base': 'Flat Machined'},
        Decimal('2999.00'),
        '#a6e22e',
        [('16KG', '', '', '16 kg', Decimal('2999.00'), 9)],
    ),
    (
        'dumbbells-and-weights',
        'FITA Pro Commercial Power Rack & 150 kg Set',
        'Full 11-gauge steel rack, Olympic barbell, and bumper plates.',
        'Complete flagship home-gym station featuring pull-up bar, J-cups, spotter arms, 20 kg Olympic bar, and 150 kg calibrated bumper plates.',
        {'Steel Gauge': '11-Gauge 3x3"', 'Included': 'Bar + 150 kg Plates', 'Max Load': '450 kg'},
        Decimal('129999.00'),
        '#ccff00',
        [('FULL', '', '', 'Rack + 150 kg', Decimal('129999.00'), 2)],  # low stock
    ),

    # 7. Resistance Bands (3 products)
    (
        'resistance-bands',
        'FITA Heavy Pull-Up & Mobility Band Set',
        '4 progressive natural latex loop bands (7 kg to 55 kg).',
        'Snap-resistant layered latex bands for assisted pull-ups, stretching, and banded squats.',
        {'Count': '4 Bands', 'Resistance': '7 kg – 55 kg', 'Material': 'Natural Latex'},
        Decimal('1499.00'),
        '#ccff00',
        [('SET4', '', '', 'Set of 4', Decimal('1499.00'), 20)],
    ),
    (
        'resistance-bands',
        'FITA Fabric Glute & Hip Circle Pack',
        'Non-slip woven cotton-latex bands that never roll or pinch.',
        'Set of 3 wide fabric resistance bands (Light, Medium, Heavy) with mesh carry pouch.',
        {'Count': '3 Bands', 'Width': '8 cm', 'Material': 'Woven Cotton-Latex'},
        Decimal('899.00'),
        '#b8ff33',
        [('SET3', '', '', 'Set of 3', Decimal('899.00'), 18)],
    ),
    (
        'resistance-bands',
        'FITA Tube Resistance Kit with Door Anchor',
        'Stackable 68 kg tube system with foam handles and ankle straps.',
        'Full-body portable cable-machine alternative for travel and home workouts.',
        {'Max Resistance': '68 kg', 'Pieces': '11-Piece Kit', 'Anchor': 'Heavy Door Anchor'},
        Decimal('1699.00'),
        '#ccff00',
        [('KIT11', '', '', '11-Piece', Decimal('1699.00'), 11)],
    ),

    # 8. Yoga Mats (3 products)
    (
        'yoga-mats',
        'FITA GripLock 6mm TPE Yoga Mat',
        'Dual-texture anti-slip surface with laser alignment lines.',
        'Eco-friendly closed-cell TPE mat that cushions knees and wrists without absorbing sweat.',
        {'Thickness': '6 mm', 'Dimensions': '183 x 61 cm', 'Material': 'Dual-Layer TPE'},
        Decimal('1299.00'),
        '#ccff00',
        [('6MM', '', '', '6 mm', Decimal('1299.00'), 19)],
    ),
    (
        'yoga-mats',
        'FITA Studio PU Natural Rubber Mat 5mm',
        'Wet-grip polyurethane top layer for hot yoga and flows.',
        'Heavy 2.8 kg natural tree-rubber base stays completely flat on wood or tile floors.',
        {'Thickness': '5 mm', 'Dimensions': '185 x 68 cm', 'Weight': '2.8 kg'},
        Decimal('3499.00'),
        '#9ee600',
        [('5MM', '', '', '5 mm', Decimal('3499.00'), 7)],
    ),
    (
        'yoga-mats',
        'FITA Extra-Wide 10mm Recovery Floor Mat',
        'Thick NBR cushioning for core work, stretching, and mobility.',
        'Includes quick-release carry strap for easy storage.',
        {'Thickness': '10 mm', 'Dimensions': '190 x 80 cm', 'Material': 'High-Density NBR'},
        Decimal('1599.00'),
        '#ccff00',
        [('10MM', '', '', '10 mm', Decimal('1599.00'), 0)],  # out of stock
    ),

    # 9. Gym Bags (3 products)
    (
        'gym-bags',
        'FITA Aero 40L Gym Duffel Bag',
        'Dedicated ventilated shoe tunnel + wet/dry laundry pocket.',
        'Water-resistant ballistic nylon duffel sized for cabin overhead bins and daily locker rooms.',
        {'Capacity': '40 Litre', 'Material': '900D Nylon', 'Compartments': 'Shoe + Wet Pocket'},
        Decimal('2499.00'),
        '#ccff00',
        [('40L', '', '', '40 L', Decimal('2499.00'), 13)],
    ),
    (
        'gym-bags',
        'FITA Tactical 30L Training Backpack',
        '16-inch padded laptop sleeve + dual shaker bottle holsters.',
        'Seamless office-to-gym backpack with Molle webbing and sternum strap.',
        {'Capacity': '30 Litre', 'Laptop Sleeve': 'Up to 16"', 'Waterproof': 'PU Coated'},
        Decimal('3299.00'),
        '#b8ff33',
        [('30L', '', '', '30 L', Decimal('3299.00'), 9)],
    ),
    (
        'gym-bags',
        'FITA Compact Sling & Belt Bag 4L',
        'Crossbody organizer for keys, earbuds, straps, and cards.',
        'Ripstop minimalist sling with magnetic quick-release buckle.',
        {'Capacity': '4 Litre', 'Strap': 'Adjustable Quick-Lock'},
        Decimal('999.00'),
        '#ccff00',
        [('4L', '', '', '4 L', Decimal('999.00'), 16)],
    ),

    # 10. Gloves & Accessories (3 products)
    (
        'gloves-and-accessories',
        'FITA Carbon-Grip Lifting Gloves',
        'Silicone-textured palm with integrated wrist-support wrap.',
        'Prevents calluses while maintaining bar feel on pull-ups, rows, and presses.',
        {'Palm': 'Amara Microfiber + Silicone', 'Wrist Wrap': 'Integrated'},
        Decimal('799.00'),
        '#ccff00',
        [
            ('M', 'M', '', '', Decimal('799.00'), 14),
            ('L', 'L', '', '', Decimal('799.00'), 11),
            ('XL', 'XL', '', '', Decimal('799.00'), 3),  # low stock
        ],
    ),
    (
        'gloves-and-accessories',
        'FITA Heavy-Duty Figure-8 Lifting Straps',
        'Double-stitched cotton webbing rated for 300 kg deadlifts.',
        'Locks your grip onto the barbell for heavy pulls and shrugs.',
        {'Rating': '300 kg', 'Material': 'Heavy Cotton Webbing'},
        Decimal('499.00'),
        '#ccff00',
        [('STD', '', '', '', Decimal('499.00'), 24)],
    ),
    (
        'gloves-and-accessories',
        'FITA Speed Bearing Jump Rope',
        '360-degree dual ball bearings with coated steel cable.',
        'Adjustable 3m cable built for double-unders and high-speed cardio conditioning.',
        {'Cable': '3m Coated Steel', 'Bearings': 'Dual 360°'},
        Decimal('649.00'),
        '#a8ff00',
        [('STD', '', '', '', Decimal('649.00'), 21)],
    ),
]


class Command(BaseCommand):
    help = 'Seed FITA with 10 categories, 32 products, variants, and local studio images.'

    def handle(self, *args, **options):
        cat_map = {}
        for name, slug, desc, order in CATEGORIES:
            cat, _ = Category.objects.update_or_create(
                slug=slug,
                defaults={'name': name, 'description': desc, 'display_order': order},
            )
            cat_map[slug] = cat

        media_root = Path(settings.MEDIA_ROOT)
        created_count = 0

        for cat_slug, name, short_desc, desc, specs, base_price, accent, variants in PRODUCTS:
            prod_slug = slugify(name)
            rel_img_path = f'products/{prod_slug}.png'
            abs_img_path = media_root / rel_img_path
            if not abs_img_path.exists():
                generate_product_image(abs_img_path, name, cat_slug, accent_hex=accent, variant_angle=0)

            product, created = Product.objects.update_or_create(
                slug=prod_slug,
                defaults={
                    'category': cat_map[cat_slug],
                    'name': name,
                    'short_description': short_desc,
                    'description': desc,
                    'specifications': specs,
                    'base_price': base_price,
                    'image': rel_img_path,
                    'is_active': True,
                },
            )
            if created:
                created_count += 1

            # Create 1 gallery detail image per product if not present
            gallery_rel = f'products/gallery/{prod_slug}-detail.png'
            gallery_abs = media_root / gallery_rel
            if not gallery_abs.exists():
                generate_product_image(gallery_abs, name, cat_slug, accent_hex=accent, variant_angle=1)
            if not product.gallery.exists():
                ProductImage.objects.create(
                    product=product,
                    image=gallery_rel,
                    alt_text=f'{name} detail view',
                    display_order=1,
                )

            for sku_suffix, size, flavor, weight, price, stock in variants:
                sku = f'FITA-{prod_slug[:16].upper()}-{sku_suffix}'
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

        self.stdout.write(
            self.style.SUCCESS(
                f'Seeded {Category.objects.count()} categories and {Product.objects.count()} products '
                f'({created_count} newly created).'
            )
        )
