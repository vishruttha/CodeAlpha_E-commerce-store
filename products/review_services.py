import io
import uuid

from django.core.files.base import ContentFile
from PIL import Image, ImageOps, UnidentifiedImageError

from orders.models import OrderItem

MAX_REVIEW_PHOTOS = 3
MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_LONGEST_SIDE = 1600
ALLOWED_PIL_FORMATS = {
    'JPEG': ('jpg', 'JPEG'),
    'PNG': ('png', 'PNG'),
    'WEBP': ('webp', 'WEBP'),
}


def get_delivered_order_item(user, product):
    """Return a DELIVERED OrderItem for (user, product), or None if not eligible."""
    if not user or not user.is_authenticated:
        return None
    return (
        OrderItem.objects.select_related('order', 'variant')
        .filter(
            order__user=user,
            order__status='DELIVERED',
            variant__product=product,
        )
        .order_by('-order__created_at')
        .first()
    )


def validate_and_process_review_photos(uploaded_files, existing_count=0):
    """
    Validate up to 3 uploaded review photos (JPG/PNG/WebP, <= 5 MB, verified by Pillow),
    strip EXIF, fix orientation, cap longest side at 1600px, and return ContentFiles.
    Returns (processed_files, photo_errors).
    """
    if not uploaded_files:
        return [], []

    errors = []
    if existing_count + len(uploaded_files) > MAX_REVIEW_PHOTOS:
        errors.append(
            f'You can upload at most {MAX_REVIEW_PHOTOS} photos per review '
            f'(currently {existing_count} attached).'
        )
        return [], errors

    processed = []
    for idx, f in enumerate(uploaded_files, start=1):
        if f.size > MAX_PHOTO_BYTES:
            errors.append(f'Photo {idx} is too large (max 5 MB).')
            continue

        try:
            f.seek(0)
            with Image.open(f) as img:
                img.verify()
        except (UnidentifiedImageError, OSError, ValueError):
            errors.append(f'Photo {idx} is not a valid JPG, PNG, or WebP image.')
            continue

        try:
            f.seek(0)
            with Image.open(f) as img:
                fmt = (img.format or '').upper()
                if fmt not in ALLOWED_PIL_FORMATS:
                    errors.append(f'Photo {idx} must be JPG, PNG, or WebP.')
                    continue

                ext, save_fmt = ALLOWED_PIL_FORMATS[fmt]
                img = ImageOps.exif_transpose(img)

                if save_fmt == 'JPEG' and img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                elif save_fmt in ('PNG', 'WEBP') and img.mode not in ('RGB', 'RGBA', 'L'):
                    img = img.convert('RGBA')

                w, h = img.size
                if max(w, h) > MAX_LONGEST_SIDE:
                    img.thumbnail((MAX_LONGEST_SIDE, MAX_LONGEST_SIDE), Image.Resampling.LANCZOS)

                buf = io.BytesIO()
                save_kwargs = {'format': save_fmt}
                if save_fmt in ('JPEG', 'WEBP'):
                    save_kwargs['quality'] = 86
                    save_kwargs['optimize'] = True
                img.save(buf, **save_kwargs)
                buf.seek(0)

                random_name = f'{uuid.uuid4().hex}.{ext}'
                processed.append(ContentFile(buf.read(), name=random_name))
        except (UnidentifiedImageError, OSError, ValueError):
            errors.append(f'Photo {idx} could not be processed.')

    return processed, errors
