from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def _hex_to_rgb(hex_color):
    hex_color = hex_color.lstrip('#')
    return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))


def _draw_category_artwork(draw, category_slug, accent_rgb, width, height, variant_angle=0):
    """Draw clean, recognizable studio product silhouettes per category."""
    cx, cy = width // 2, height // 2 - 15
    metal = (48, 53, 62)
    dark = (24, 27, 33)
    light = (210, 216, 224)
    offset = 14 if variant_angle == 1 else 0

    if 'protein' in category_slug:
        # Supplement tub
        draw.rounded_rectangle([cx - 110 + offset, cy - 120, cx + 110 + offset, cy + 130], radius=24, fill=dark, outline=accent_rgb, width=4)
        draw.rounded_rectangle([cx - 98 + offset, cy - 150, cx + 98 + offset, cy - 114], radius=10, fill=metal, outline=light, width=2)
        draw.rectangle([cx - 108 + offset, cy - 45, cx + 108 + offset, cy + 55], fill=accent_rgb)
        draw.rectangle([cx - 75 + offset, cy - 15, cx + 75 + offset, cy + 25], fill=dark)
    elif 'shaker' in category_slug:
        # Shaker bottle
        draw.polygon([(cx - 75, cy - 90), (cx + 75, cy - 90), (cx + 58, cy + 135), (cx - 58, cy + 135)], fill=dark, outline=accent_rgb, width=4)
        draw.rounded_rectangle([cx - 82, cy - 125, cx + 82, cy - 88], radius=10, fill=metal, outline=light, width=2)
        draw.rounded_rectangle([cx - 30, cy - 158, cx + 15, cy - 122], radius=6, fill=accent_rgb)
        draw.line([(cx - 42, cy - 20), (cx + 42, cy - 20)], fill=accent_rgb, width=4)
        draw.line([(cx - 38, cy + 25), (cx + 38, cy + 25)], fill=light, width=2)
    elif 'blender' in category_slug:
        # High-speed blender
        draw.rounded_rectangle([cx - 80, cy + 45, cx + 80, cy + 140], radius=18, fill=metal, outline=light, width=3)
        draw.polygon([(cx - 72, cy - 125), (cx + 72, cy - 125), (cx + 55, cy + 45), (cx - 55, cy + 45)], fill=dark, outline=accent_rgb, width=4)
        draw.ellipse([cx - 22, cy + 70, cx + 22, cy + 114], fill=accent_rgb)
        draw.rounded_rectangle([cx - 78, cy - 148, cx + 78, cy - 122], radius=8, fill=metal)
    elif 'shoe' in category_slug:
        # Athletic trainer silhouette
        draw.rounded_rectangle([cx - 145, cy + 45, cx + 145, cy + 90], radius=18, fill=light, outline=accent_rgb, width=3)
        draw.polygon([(cx - 130, cy + 45), (cx - 95, cy - 70), (cx - 15, cy - 55), (cx + 55, cy - 15), (cx + 135, cy + 15), (cx + 135, cy + 45)], fill=dark, outline=accent_rgb, width=4)
        draw.line([(cx - 70, cy + 10), (cx + 50, cy - 10)], fill=accent_rgb, width=6)
    elif 'wear' in category_slug:
        # Performance tee / apparel
        draw.polygon([
            (cx - 55, cy - 130), (cx + 55, cy - 130),
            (cx + 155, cy - 60), (cx + 125, cy + 5), (cx + 85, cy - 20),
            (cx + 85, cy + 135), (cx - 85, cy + 135), (cx - 85, cy - 20),
            (cx - 125, cy + 5), (cx - 155, cy - 60),
        ], fill=dark, outline=accent_rgb, width=4)
        draw.arc([cx - 40, cy - 148, cx + 40, cy - 105], 0, 180, fill=accent_rgb, width=4)
        draw.line([(cx - 45, cy - 25), (cx + 45, cy - 25)], fill=accent_rgb, width=5)
    elif 'dumbbell' in category_slug:
        # Hex dumbbell
        draw.rectangle([cx - 95, cy - 14, cx + 95, cy + 14], fill=light)
        draw.rounded_rectangle([cx - 155, cy - 85, cx - 80, cy + 85], radius=16, fill=dark, outline=accent_rgb, width=5)
        draw.rounded_rectangle([cx + 80, cy - 85, cx + 155, cy + 85], radius=16, fill=dark, outline=accent_rgb, width=5)
    elif 'band' in category_slug:
        # Resistance loop bands
        draw.ellipse([cx - 135, cy - 85, cx + 135, cy + 85], outline=accent_rgb, width=18)
        draw.ellipse([cx - 95, cy - 55, cx + 95, cy + 55], outline=light, width=10)
    elif 'yoga' in category_slug:
        # Rolled yoga mat
        draw.rounded_rectangle([cx - 145, cy - 55, cx + 145, cy + 65], radius=45, fill=dark, outline=accent_rgb, width=4)
        draw.ellipse([cx + 75, cy - 55, cx + 145, cy + 65], fill=metal, outline=accent_rgb, width=4)
        draw.ellipse([cx + 95, cy - 30, cx + 125, cy + 30], fill=dark, outline=light, width=2)
    elif 'bag' in category_slug:
        # Gym duffel bag
        draw.rounded_rectangle([cx - 145, cy - 55, cx + 145, cy + 95], radius=28, fill=dark, outline=accent_rgb, width=4)
        draw.arc([cx - 65, cy - 125, cx + 65, cy - 15], 180, 360, fill=accent_rgb, width=6)
        draw.line([(cx - 140, cy + 20), (cx + 140, cy + 20)], fill=metal, width=5)
    else:
        # Gloves & accessories
        draw.rounded_rectangle([cx - 110, cy - 85, cx - 15, cy + 95], radius=22, fill=dark, outline=accent_rgb, width=4)
        draw.rounded_rectangle([cx + 15, cy - 85, cx + 110, cy + 95], radius=22, fill=dark, outline=accent_rgb, width=4)
        draw.rectangle([cx - 102, cy + 45, cx - 23, cy + 75], fill=accent_rgb)
        draw.rectangle([cx + 23, cy + 45, cx + 102, cy + 75], fill=accent_rgb)


def generate_product_image(output_path: Path, product_name: str, category_slug: str, accent_hex='#ccff00', variant_angle=0):
    """Generate a crisp local PNG studio render for a product."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    width, height = 800, 600
    bg = (13, 15, 19)
    accent_rgb = _hex_to_rgb(accent_hex)

    img = Image.new('RGB', (width, height), bg)
    draw = ImageDraw.Draw(img)

    # Subtle studio floor glow & grid accents
    draw.ellipse([160, 410, 640, 520], fill=(20, 24, 30), outline=(34, 39, 48), width=2)
    for x in range(80, width, 160):
        draw.line([(x, 0), (x, height)], fill=(18, 21, 26), width=1)

    _draw_category_artwork(draw, category_slug, accent_rgb, width, height, variant_angle=variant_angle)

    # Minimal corner label
    font = ImageFont.load_default()
    badge_text = 'FITA STUDIO' if variant_angle == 0 else 'DETAIL VIEW'
    draw.text((28, 24), badge_text, fill=accent_rgb, font=font)
    draw.text((28, height - 34), product_name[:46].upper(), fill=(148, 158, 174), font=font)

    img.save(output_path, format='PNG', optimize=True)
