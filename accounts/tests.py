from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from orders.models import Order

from .models import Address


class AccountAuthTests(TestCase):
    def test_register_creates_user_with_hashed_password_and_profile(self):
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'aarav',
                'email': 'Aarav@Example.com',
                'first_name': 'Aarav',
                'last_name': 'Sharma',
                'phone': '9876543210',
                'password1': 'StrongPass#2026',
                'password2': 'StrongPass#2026',
            },
        )
        self.assertRedirects(response, reverse('products:home'))
        user = User.objects.get(username='aarav')
        self.assertEqual(user.email, 'aarav@example.com')
        self.assertNotEqual(user.password, 'StrongPass#2026')
        self.assertTrue(user.check_password('StrongPass#2026'))
        self.assertEqual(user.profile.phone, '9876543210')

    def test_register_rejects_duplicate_email(self):
        User.objects.create_user(username='existing', email='dup@example.com', password='Password#123')
        response = self.client.post(
            reverse('accounts:register'),
            {
                'username': 'newuser',
                'email': 'DUP@example.com',
                'first_name': 'New',
                'last_name': 'User',
                'password1': 'StrongPass#2026',
                'password2': 'StrongPass#2026',
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'An account with this email already exists.')
        self.assertFalse(User.objects.filter(username='newuser').exists())

    def test_login_valid_and_invalid(self):
        User.objects.create_user(username='priya', email='priya@example.com', password='Password#123')

        bad_resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'priya', 'password': 'wrong'},
        )
        self.assertEqual(bad_resp.status_code, 200)
        self.assertFalse(bad_resp.wsgi_request.user.is_authenticated)

        good_resp = self.client.post(
            reverse('accounts:login'),
            {'username': 'priya', 'password': 'Password#123'},
        )
        self.assertRedirects(good_resp, reverse('products:home'))

    def test_logout_requires_post(self):
        User.objects.create_user(username='rohan', password='Password#123')
        self.client.login(username='rohan', password='Password#123')

        get_resp = self.client.get(reverse('accounts:logout'))
        self.assertEqual(get_resp.status_code, 405)

        post_resp = self.client.post(reverse('accounts:logout'))
        self.assertRedirects(post_resp, reverse('products:home'))
        self.assertFalse(post_resp.wsgi_request.user.is_authenticated)


class ProfileAndAddressTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create_user(
            username='user1', email='u1@example.com', password='Password#123', first_name='User1'
        )
        self.user2 = User.objects.create_user(
            username='user2', email='u2@example.com', password='Password#123', first_name='User2'
        )

    def test_profile_requires_login(self):
        resp = self.client.get(reverse('accounts:profile'))
        self.assertRedirects(resp, f"{reverse('accounts:login')}?next={reverse('accounts:profile')}")

    def test_add_address_validates_pincode_and_sets_default(self):
        self.client.login(username='user1', password='Password#123')

        bad_resp = self.client.post(
            reverse('accounts:address_add'),
            {
                'full_name': 'User One',
                'phone': '9876543210',
                'address_line1': '12 MG Road',
                'city': 'Bengaluru',
                'state': 'Karnataka',
                'pincode': '1234',  # invalid 4-digit PIN
            },
            follow=True,
        )
        self.assertContains(bad_resp, 'Enter a valid 6-digit Indian PIN code.')
        self.assertEqual(Address.objects.filter(user=self.user1).count(), 0)

        self.client.post(
            reverse('accounts:address_add'),
            {
                'full_name': 'User One',
                'phone': '9876543210',
                'address_line1': '12 MG Road',
                'city': 'Bengaluru',
                'state': 'Karnataka',
                'pincode': '560001',
            },
        )
        addr = Address.objects.get(user=self.user1)
        self.assertTrue(addr.is_default)

    def test_user_cannot_delete_or_modify_other_users_address(self):
        other_addr = Address.objects.create(
            user=self.user2,
            full_name='User Two',
            phone='9876543211',
            address_line1='99 Park St',
            city='Kolkata',
            state='West Bengal',
            pincode='700016',
        )
        self.client.login(username='user1', password='Password#123')

        del_resp = self.client.post(reverse('accounts:address_delete', args=[other_addr.pk]))
        self.assertEqual(del_resp.status_code, 404)
        self.assertTrue(Address.objects.filter(pk=other_addr.pk).exists())

        def_resp = self.client.post(reverse('accounts:address_default', args=[other_addr.pk]))
        self.assertEqual(def_resp.status_code, 404)

    def test_profile_shows_only_own_orders(self):
        Order.objects.create(
            order_number='FITA-0001',
            user=self.user1,
            full_name='User1',
            phone='9876543210',
            address_line1='12 MG Road',
            city='Bengaluru',
            state='Karnataka',
            pincode='560001',
            payment_method='COD',
            subtotal=Decimal('1000.00'),
            delivery_charge=Decimal('0.00'),
            total=Decimal('1000.00'),
        )
        Order.objects.create(
            order_number='FITA-0002',
            user=self.user2,
            full_name='User2',
            phone='9876543211',
            address_line1='99 Park St',
            city='Kolkata',
            state='West Bengal',
            pincode='700016',
            payment_method='COD',
            subtotal=Decimal('2000.00'),
            delivery_charge=Decimal('0.00'),
            total=Decimal('2000.00'),
        )
        self.client.login(username='user1', password='Password#123')
        resp = self.client.get(reverse('accounts:profile'))
        self.assertContains(resp, 'FITA-0001')
        self.assertNotContains(resp, 'FITA-0002')
