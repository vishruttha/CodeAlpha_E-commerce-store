import io
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import User
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from PIL import Image

from orders.models import Order, OrderItem
from products.models import Category, Product, Review, ReviewImage
from products.templatetags.currency_tags import format_indian_number


def _make_test_image_bytes(size=(2000, 1200), fmt='JPEG'):
    buf = io.BytesIO()
    img = Image.new('RGB', size, (180, 220, 60))
    img.save(buf, format=fmt)
    return buf.getvalue()


class CurrencyFormatterTests(TestCase):
    def test_indian_rupee_formatting(self):
        self.assertEqual(format_indian_number(Decimal('129999.00')), '₹1,29,999')
        self.assertEqual(format_indian_number(Decimal('5399.00')), '₹5,399')
        self.assertEqual(format_indian_number(Decimal('599.00')), '₹599')
        self.assertEqual(format_indian_number(Decimal('1299.50')), '₹1,299.50')


class ProductCatalogAndGenderTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_products')

    def test_seed_creates_neutral_products_and_verified_images(self):
        self.assertGreaterEqual(Product.objects.filter(is_active=True).count(), 30)
        for product in Product.objects.filter(is_active=True):
            self.assertNotIn('FITA', product.name.upper())
            if product.image:
                img_path = Path(settings.MEDIA_ROOT) / product.image.name
                self.assertTrue(img_path.exists(), f'Missing image: {img_path}')
                self.assertGreater(img_path.stat().st_size, 20480)
                with Image.open(img_path) as im:
                    self.assertGreaterEqual(im.width, 800)

    def test_gender_filters_separate_men_women_and_accessories(self):
        men_resp = self.client.get(reverse('products:list'), {'gender': 'men'})
        self.assertEqual(men_resp.status_code, 200)
        self.assertContains(men_resp, 'Compression T-Shirt')
        self.assertNotContains(men_resp, 'High-Support Sports Bra')
        self.assertNotContains(men_resp, 'Whey Protein Isolate 90%')

        women_resp = self.client.get(reverse('products:list'), {'gender': 'women'})
        self.assertEqual(women_resp.status_code, 200)
        self.assertContains(women_resp, 'High-Support Sports Bra')
        self.assertNotContains(women_resp, 'Compression T-Shirt')
        self.assertNotContains(women_resp, 'Whey Protein Isolate 90%')

        acc_resp = self.client.get(reverse('products:list'), {'gender': 'none'})
        self.assertEqual(acc_resp.status_code, 200)
        self.assertContains(acc_resp, 'Whey Protein Isolate 90%')
        self.assertNotContains(acc_resp, 'Compression T-Shirt')
        self.assertNotContains(acc_resp, 'High-Support Sports Bra')

    def test_catalog_search_price_and_stock_states(self):
        list_resp = self.client.get(reverse('products:list'), {'q': 'Whey'})
        self.assertContains(list_resp, 'Whey Protein Isolate 90%')

        price_resp = self.client.get(reverse('products:list'), {'min_price': '100000'})
        self.assertContains(price_resp, 'Commercial Power Rack')
        self.assertContains(price_resp, '₹1,29,999')

        oos_product = Product.objects.get(slug='1500w-quiet-smoothie-blender')
        resp_oos = self.client.get(reverse('products:detail', args=[oos_product.slug]))
        self.assertContains(resp_oos, 'Out of Stock')

        low_product = Product.objects.get(slug='commercial-power-rack-150-kg-bumper-set')
        resp_low = self.client.get(reverse('products:detail', args=[low_product.slug]))
        self.assertContains(resp_low, 'Only 2 left')


class VerifiedReviewAndPhotoTests(TestCase):
    def setUp(self):
        self.buyer = User.objects.create_user(username='verified_buyer', password='Password#123')
        self.non_buyer = User.objects.create_user(username='random_user', password='Password#123')
        self.cat = Category.objects.create(name='Tops', slug='tops-test')
        self.product = Product.objects.create(
            category=self.cat,
            gender='women',
            name="Women's Test Bra",
            slug='womens-test-bra',
            short_description='For high-impact running',
            description='Supportive sports bra.',
            base_price=Decimal('1399.00'),
        )
        self.variant = self.product.variants.create(
            sku='WTB-M', size='M', price=Decimal('1399.00'), stock=10
        )

    def _create_order(self, user, status='DELIVERED', order_num='ORD-1'):
        order = Order.objects.create(
            order_number=order_num,
            user=user,
            full_name=user.username,
            phone='9876543210',
            address_line1='10 MG Road',
            city='Bengaluru',
            state='Karnataka',
            pincode='560001',
            payment_method='COD',
            status=status,
            subtotal=self.variant.price,
            delivery_charge=Decimal('99.00'),
            total=self.variant.price + Decimal('99.00'),
        )
        return OrderItem.objects.create(
            order=order,
            variant=self.variant,
            product_name=self.product.name,
            variant_label='M',
            price_at_purchase=self.variant.price,
            quantity=1,
        )

    def test_review_rejected_without_purchase_or_when_not_delivered(self):
        url = reverse('products:review_submit', args=[self.product.slug])

        # Non-buyer rejected
        self.client.login(username='random_user', password='Password#123')
        resp1 = self.client.post(url, {'rating': 5, 'title': 'Nice', 'body': 'Good'})
        self.assertEqual(resp1.status_code, 403)

        # Buyer with PLACED (not DELIVERED) order rejected
        self._create_order(self.buyer, status='PLACED', order_num='ORD-PLACED')
        self.client.logout()
        self.client.login(username='verified_buyer', password='Password#123')
        resp2 = self.client.post(url, {'rating': 5, 'title': 'Nice', 'body': 'Good'})
        self.assertEqual(resp2.status_code, 403)
        self.assertEqual(Review.objects.count(), 0)

    def test_review_accepted_when_delivered_and_duplicate_rejected_at_db(self):
        oi = self._create_order(self.buyer, status='DELIVERED', order_num='ORD-DEL')
        self.client.login(username='verified_buyer', password='Password#123')
        url = reverse('products:review_submit', args=[self.product.slug])

        resp = self.client.post(url, {'rating': 5, 'title': 'Great fit', 'body': 'Very comfortable.'})
        self.assertRedirects(resp, reverse('products:detail', args=[self.product.slug]))
        self.assertEqual(Review.objects.count(), 1)

        with self.assertRaises(IntegrityError):
            Review.objects.create(
                user=self.buyer,
                product=self.product,
                order_item=oi,
                rating=4,
                title='Dup',
                body='Dup',
            )

    def test_average_rating_excludes_unapproved_reviews(self):
        oi1 = self._create_order(self.buyer, status='DELIVERED', order_num='ORD-A')
        oi2 = self._create_order(self.non_buyer, status='DELIVERED', order_num='ORD-B')

        Review.objects.create(
            user=self.buyer, product=self.product, order_item=oi1, rating=5, title='A', body='A', approved=True
        )
        Review.objects.create(
            user=self.non_buyer, product=self.product, order_item=oi2, rating=1, title='B', body='B', approved=False
        )
        summary = self.product.get_rating_summary()
        self.assertEqual(summary['review_count'], 1)
        self.assertEqual(summary['avg_rating'], 5.0)

    def test_photo_validation_and_cleanup_on_review_delete(self):
        self._create_order(self.buyer, status='DELIVERED', order_num='ORD-PHOTO')
        self.client.login(username='verified_buyer', password='Password#123')
        url = reverse('products:review_submit', args=[self.product.slug])

        # Non-image renamed to .jpg rejected
        fake_img = SimpleUploadedFile('evil.jpg', b'not-an-image', content_type='image/jpeg')
        resp_fake = self.client.post(
            url,
            {'rating': 5, 'title': 'Test', 'body': 'Body', 'photos': [fake_img]},
        )
        self.assertEqual(resp_fake.status_code, 400)
        self.assertContains(resp_fake, 'not a valid JPG, PNG, or WebP image', status_code=400)

        # Over 5 MB rejected
        big_file = SimpleUploadedFile('big.jpg', b'x' * (5 * 1024 * 1024 + 10), content_type='image/jpeg')
        resp_big = self.client.post(
            url,
            {'rating': 5, 'title': 'Test', 'body': 'Body', 'photos': [big_file]},
        )
        self.assertEqual(resp_big.status_code, 400)
        self.assertContains(resp_big, 'Photo 1 is too large (max 5 MB).', status_code=400)

        # More than 3 photos rejected
        valid_bytes = _make_test_image_bytes(size=(2000, 1200), fmt='JPEG')
        four_photos = [
            SimpleUploadedFile(f'p{i}.jpg', valid_bytes, content_type='image/jpeg') for i in range(4)
        ]
        resp_four = self.client.post(
            url,
            {'rating': 5, 'title': 'Test', 'body': 'Body', 'photos': four_photos},
        )
        self.assertEqual(resp_four.status_code, 400)
        self.assertContains(resp_four, 'at most 3 photos', status_code=400)

        # Valid photo accepted, resized <= 1600px, and deleted from disk on review delete
        good_photo = SimpleUploadedFile('my_personal_name.jpg', valid_bytes, content_type='image/jpeg')
        resp_ok = self.client.post(
            url,
            {'rating': 5, 'title': 'Clean photo', 'body': 'Looks great', 'photos': [good_photo]},
        )
        self.assertRedirects(resp_ok, reverse('products:detail', args=[self.product.slug]))

        ri = ReviewImage.objects.get()
        self.assertNotIn('my_personal_name', ri.image.name)
        saved_path = Path(settings.MEDIA_ROOT) / ri.image.name
        self.assertTrue(saved_path.exists())
        with Image.open(saved_path) as saved_img:
            self.assertLessEqual(max(saved_img.size), 1600)

        ri.review.delete()
        self.assertFalse(saved_path.exists())
