from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from products.models import Category, Product, ProductVariant
from products.templatetags.currency_tags import format_indian_number


class CurrencyFormatterTests(TestCase):
    def test_indian_rupee_formatting(self):
        self.assertEqual(format_indian_number(Decimal('129999.00')), '₹1,29,999')
        self.assertEqual(format_indian_number(Decimal('5399.00')), '₹5,399')
        self.assertEqual(format_indian_number(Decimal('599.00')), '₹599')
        self.assertEqual(format_indian_number(Decimal('1299.50')), '₹1,299.50')


class ProductCatalogTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('seed_products')

    def test_seed_creates_at_least_30_products_and_all_images_exist(self):
        self.assertEqual(Category.objects.count(), 10)
        self.assertGreaterEqual(Product.objects.count(), 30)
        for product in Product.objects.all():
            self.assertTrue(bool(product.image))
            img_path = Path(settings.MEDIA_ROOT) / product.image.name
            self.assertTrue(img_path.exists(), f'Missing image: {img_path}')

    def test_home_and_catalog_filters(self):
        home_resp = self.client.get(reverse('products:home'))
        self.assertEqual(home_resp.status_code, 200)

        list_resp = self.client.get(reverse('products:list'), {'q': 'Whey'})
        self.assertEqual(list_resp.status_code, 200)
        self.assertContains(list_resp, 'FITA Gold Whey Isolate 90%')

        cat_resp = self.client.get(reverse('products:list'), {'category': 'shoes'})
        self.assertEqual(cat_resp.status_code, 200)
        self.assertContains(cat_resp, 'FITA MetCon Carbon Trainer')
        self.assertNotContains(cat_resp, 'FITA Gold Whey Isolate 90%')

        price_resp = self.client.get(reverse('products:list'), {'min_price': '100000'})
        self.assertContains(price_resp, 'FITA Pro Commercial Power Rack')
        self.assertContains(price_resp, '₹1,29,999')

        sort_resp = self.client.get(reverse('products:list'), {'sort': 'price_desc'})
        self.assertEqual(sort_resp.status_code, 200)

    def test_product_detail_low_stock_and_out_of_stock(self):
        # Blender out of stock product
        oos_product = Product.objects.get(slug='fita-studio-quiet-smoothie-pro-1500w')
        resp_oos = self.client.get(reverse('products:detail', args=[oos_product.slug]))
        self.assertEqual(resp_oos.status_code, 200)
        self.assertContains(resp_oos, 'Out of Stock')

        # Power rack low stock (2 left)
        low_product = Product.objects.get(slug='fita-pro-commercial-power-rack-150-kg-set')
        resp_low = self.client.get(reverse('products:detail', args=[low_product.slug]))
        self.assertEqual(resp_low.status_code, 200)
        self.assertContains(resp_low, 'Only 2 left')
