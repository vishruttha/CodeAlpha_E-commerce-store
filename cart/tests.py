import json
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from cart.models import Cart, CartItem
from products.models import Category, Product, ProductVariant


class CartTests(TestCase):
    def setUp(self):
        self.cat = Category.objects.create(name='Supplements', slug='supplements')
        self.product = Product.objects.create(
            category=self.cat,
            name='Whey Test',
            slug='whey-test',
            short_description='Test whey',
            description='Full desc',
            base_price=Decimal('1000.00'),
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku='WHEY-1',
            flavor='Choc',
            weight='1 kg',
            price=Decimal('1000.00'),
            stock=3,
        )
        self.oos_variant = ProductVariant.objects.create(
            product=self.product,
            sku='WHEY-OOS',
            flavor='Vanilla',
            weight='1 kg',
            price=Decimal('1000.00'),
            stock=0,
        )

    def test_guest_add_update_remove_and_delivery_threshold(self):
        # Add 1 (subtotal 1000 -> delivery 99 -> total 1099)
        resp = self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 1}),
            content_type='application/json',
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()['cart']
        self.assertEqual(data['item_count'], 1)
        self.assertEqual(data['subtotal'], '1000.00')
        self.assertEqual(data['delivery_charge'], '99.00')
        self.assertEqual(data['total'], '1099.00')

        item_id = data['items'][0]['id']

        # Update to 2 (subtotal 2000 >= 1999 -> free delivery!)
        upd = self.client.post(
            reverse('cart:api_update'),
            data=json.dumps({'item_id': item_id, 'quantity': 2}),
            content_type='application/json',
        )
        self.assertEqual(upd.status_code, 200)
        upd_data = upd.json()['cart']
        self.assertEqual(upd_data['delivery_charge'], '0.00')
        self.assertEqual(upd_data['total'], '2000.00')

        # Remove item
        rem = self.client.post(
            reverse('cart:api_remove'),
            data=json.dumps({'item_id': item_id}),
            content_type='application/json',
        )
        self.assertEqual(rem.status_code, 200)
        self.assertTrue(rem.json()['cart']['is_empty'])

    def test_cannot_exceed_stock_or_add_out_of_stock(self):
        # Out of stock
        resp_oos = self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.oos_variant.id, 'quantity': 1}),
            content_type='application/json',
        )
        self.assertEqual(resp_oos.status_code, 400)

        # Exceed stock (stock is 3, request 4)
        resp_over = self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 4}),
            content_type='application/json',
        )
        self.assertEqual(resp_over.status_code, 400)

        # Add 2, then try to add 2 more (total 4 > 3)
        self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 2}),
            content_type='application/json',
        )
        resp_over2 = self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 2}),
            content_type='application/json',
        )
        self.assertEqual(resp_over2.status_code, 400)

    def test_guest_cart_merges_into_user_cart_on_login(self):
        user = User.objects.create_user(username='buyer', password='Password#123')
        user_cart = Cart.objects.create(user=user)
        CartItem.objects.create(
            cart=user_cart,
            variant=self.variant,
            quantity=2,
            unit_price_snapshot=self.variant.price,
        )

        # Guest adds 2 of same variant (2 + 2 = 4, should cap at stock=3)
        self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 2}),
            content_type='application/json',
        )

        self.client.post(
            reverse('accounts:login'),
            {'username': 'buyer', 'password': 'Password#123'},
        )
        merged = CartItem.objects.get(cart=user_cart, variant=self.variant)
        self.assertEqual(merged.quantity, 3)

    def test_price_change_and_out_of_stock_block_checkout(self):
        self.client.post(
            reverse('cart:api_add'),
            data=json.dumps({'variant_id': self.variant.id, 'quantity': 1}),
            content_type='application/json',
        )

        # Admin changes price
        self.variant.price = Decimal('1200.00')
        self.variant.save()

        cart_resp = self.client.get(reverse('cart:api_get')).json()['cart']
        self.assertTrue(cart_resp['has_issues'])
        self.assertEqual(cart_resp['items'][0]['issue_type'], 'price_changed')

        page_resp = self.client.get(reverse('cart:detail'))
        self.assertContains(page_resp, 'Checkout Blocked')

        # Acknowledge new price
        item_id = cart_resp['items'][0]['id']
        ack_resp = self.client.post(
            reverse('cart:api_ack_price'),
            data=json.dumps({'item_id': item_id}),
            content_type='application/json',
        ).json()['cart']
        self.assertFalse(ack_resp['has_issues'])

        # Now variant sells out
        self.variant.stock = 0
        self.variant.save()
        oos_cart = self.client.get(reverse('cart:api_get')).json()['cart']
        self.assertTrue(oos_cart['has_issues'])
        self.assertEqual(oos_cart['items'][0]['issue_type'], 'out_of_stock')
