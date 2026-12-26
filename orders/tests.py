from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from cart.models import Cart, CartItem
from orders.models import Order
from products.models import Category, Product, ProductVariant


class OrderProcessingTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(username='buyer1', password='Password#123')
        self.user2 = User.objects.create_user(username='buyer2', password='Password#123')
        self.cat = Category.objects.create(name='Weights', slug='weights')
        self.product = Product.objects.create(
            category=self.cat,
            name='Hex Dumbbell 10kg',
            slug='hex-dumbbell-10kg',
            short_description='Rubber hex',
            description='Full desc',
            base_price=Decimal('1500.00'),
        )
        self.variant = ProductVariant.objects.create(
            product=self.product,
            sku='HEX-10',
            weight='10 kg',
            price=Decimal('1500.00'),
            stock=5,
        )
        self.last_variant = ProductVariant.objects.create(
            product=self.product,
            sku='HEX-LAST',
            weight='20 kg',
            price=Decimal('3000.00'),
            stock=1,
        )

    def _checkout_payload(self, payment_method='COD', demo_outcome='success', idempotency_key='key-1'):
        return {
            'full_name': 'Aarav Mehta',
            'phone': '9876543210',
            'address_line1': '42 Indiranagar',
            'address_line2': '100 Feet Road',
            'city': 'Bengaluru',
            'state': 'Karnataka',
            'pincode': '560038',
            'payment_method': payment_method,
            'demo_outcome': demo_outcome,
            'idempotency_key': idempotency_key,
        }

    def test_checkout_requires_login(self):
        resp = self.client.get(reverse('orders:checkout'))
        self.assertRedirects(resp, f"{reverse('accounts:login')}?next={reverse('orders:checkout')}")

    def test_successful_cod_order_decrements_stock_and_clears_cart(self):
        self.client.login(username='buyer1', password='Password#123')
        cart = Cart.objects.create(user=self.user1)
        CartItem.objects.create(
            cart=cart,
            variant=self.variant,
            quantity=1,
            unit_price_snapshot=self.variant.price,
        )

        resp = self.client.post(
            reverse('orders:checkout'),
            self._checkout_payload(payment_method='COD', idempotency_key='cod-1'),
        )
        order = Order.objects.get(user=self.user1)
        self.assertRedirects(resp, reverse('orders:confirmation', args=[order.order_number]))
        # 1500 < 1999 -> delivery 99 -> total 1599
        self.assertEqual(order.subtotal, Decimal('1500.00'))
        self.assertEqual(order.delivery_charge, Decimal('99.00'))
        self.assertEqual(order.total, Decimal('1599.00'))
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().price_at_purchase, Decimal('1500.00'))

        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 4)
        self.assertEqual(cart.items.count(), 0)

    def test_failed_demo_payment_preserves_cart_and_stock(self):
        self.client.login(username='buyer1', password='Password#123')
        cart = Cart.objects.create(user=self.user1)
        CartItem.objects.create(
            cart=cart,
            variant=self.variant,
            quantity=2,
            unit_price_snapshot=self.variant.price,
        )

        resp = self.client.post(
            reverse('orders:checkout'),
            self._checkout_payload(payment_method='DEMO_ONLINE', demo_outcome='failure', idempotency_key='fail-1'),
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Demo online payment failed (simulated failure).')
        self.assertEqual(Order.objects.count(), 0)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 5)
        self.assertEqual(cart.items.count(), 1)

    def test_duplicate_order_prevented_by_idempotency_key(self):
        self.client.login(username='buyer1', password='Password#123')
        cart = Cart.objects.create(user=self.user1)
        CartItem.objects.create(
            cart=cart,
            variant=self.variant,
            quantity=2,
            unit_price_snapshot=self.variant.price,
        )

        payload = self._checkout_payload(payment_method='DEMO_ONLINE', demo_outcome='success', idempotency_key='dup-99')
        resp1 = self.client.post(reverse('orders:checkout'), payload)
        order = Order.objects.get(user=self.user1)
        self.assertRedirects(resp1, reverse('orders:confirmation', args=[order.order_number]))

        # Simulate duplicate POST with same idempotency_key (e.g. double click / retry)
        CartItem.objects.create(
            cart=cart,
            variant=self.variant,
            quantity=2,
            unit_price_snapshot=self.variant.price,
        )
        resp2 = self.client.post(reverse('orders:checkout'), payload)
        self.assertRedirects(resp2, reverse('orders:confirmation', args=[order.order_number]))
        self.assertEqual(Order.objects.filter(user=self.user1).count(), 1)
        self.variant.refresh_from_db()
        self.assertEqual(self.variant.stock, 3)  # decremented only once

    def test_two_buyers_wanting_last_item(self):
        # Both buyers add the last 1 unit to their carts
        cart1 = Cart.objects.create(user=self.user1)
        CartItem.objects.create(
            cart=cart1,
            variant=self.last_variant,
            quantity=1,
            unit_price_snapshot=self.last_variant.price,
        )
        cart2 = Cart.objects.create(user=self.user2)
        CartItem.objects.create(
            cart=cart2,
            variant=self.last_variant,
            quantity=1,
            unit_price_snapshot=self.last_variant.price,
        )

        # Buyer 1 checks out first and succeeds
        self.client.login(username='buyer1', password='Password#123')
        resp1 = self.client.post(
            reverse('orders:checkout'),
            self._checkout_payload(idempotency_key='b1-last'),
        )
        order1 = Order.objects.get(user=self.user1)
        self.assertRedirects(resp1, reverse('orders:confirmation', args=[order1.order_number]))

        self.last_variant.refresh_from_db()
        self.assertEqual(self.last_variant.stock, 0)

        # Buyer 2 attempts checkout and is blocked cleanly without negative stock
        self.client.logout()
        self.client.login(username='buyer2', password='Password#123')
        resp2 = self.client.post(
            reverse('orders:checkout'),
            self._checkout_payload(idempotency_key='b2-last'),
            follow=True,
        )
        self.assertContains(resp2, 'Out of stock')
        self.assertEqual(Order.objects.filter(user=self.user2).count(), 0)
        self.last_variant.refresh_from_db()
        self.assertEqual(self.last_variant.stock, 0)

    def test_user_cannot_view_another_users_order(self):
        order = Order.objects.create(
            order_number='FITA-SECRET',
            user=self.user1,
            full_name='Buyer 1',
            phone='9876543210',
            address_line1='12 MG Road',
            city='Bengaluru',
            state='Karnataka',
            pincode='560001',
            payment_method='COD',
            subtotal=Decimal('1500.00'),
            delivery_charge=Decimal('99.00'),
            total=Decimal('1599.00'),
        )
        self.client.login(username='buyer2', password='Password#123')
        resp = self.client.get(reverse('orders:confirmation', args=[order.order_number]))
        self.assertEqual(resp.status_code, 404)
