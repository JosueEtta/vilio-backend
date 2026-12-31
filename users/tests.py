import hashlib
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import EmailVerification, LoginAttempt, RegisteredDevice


User = get_user_model()


class UserManagerTests(TestCase):
    def test_create_user_normalizes_email(self):
        user = User.objects.create_user(
            email="  Reader@Example.COM ",
            password="safe-test-password",
        )

        self.assertEqual(user.email, "reader@example.com")
        self.assertTrue(user.check_password("safe-test-password"))
        self.assertFalse(user.is_active)
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)

    def test_email_lookup_is_case_insensitive(self):
        user = User.objects.create_user(
            email="reader@example.com",
            password="safe-test-password",
        )

        self.assertEqual(
            User.objects.get_by_natural_key("READER@EXAMPLE.COM"),
            user,
        )

    def test_duplicate_email_is_rejected_case_insensitively(self):
        User.objects.create_user(
            email="reader@example.com",
            password="safe-test-password",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    email="READER@EXAMPLE.COM",
                    password="another-password",
                )

    def test_create_superuser_sets_django_admin_flags(self):
        user = User.objects.create_superuser(
            email="admin@example.com",
            password="safe-test-password",
        )

        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_active)


class UserModelTests(TestCase):
    def test_email_cannot_be_changed_after_creation(self):
        user = User.objects.create_user(
            email="reader@example.com",
            password="safe-test-password",
        )
        user.email = "new-address@example.com"

        with self.assertRaisesMessage(
            ValueError,
            "A Vilio account email address cannot be changed.",
        ):
            user.save()

    def test_soft_delete_disables_account_and_keeps_user_row(self):
        user = User.objects.create_user(
            email="author@example.com",
            password="safe-test-password",
            is_author=True,
            is_active=True,
        )

        user.soft_delete()
        user.refresh_from_db()

        self.assertFalse(user.is_active)
        self.assertIsNotNone(user.deleted_at)
        self.assertTrue(User.objects.filter(pk=user.pk).exists())
        self.assertTrue(user.is_author)
        self.assertEqual(user.first_name, "")

    def test_soft_delete_does_not_replace_existing_deletion_timestamp(self):
        user = User.objects.create_user(
            email="author@example.com",
            password="safe-test-password",
            is_active=True,
        )
        user.deleted_at = timezone.now()
        user.is_active = False
        user.save()
        original_deleted_at = user.deleted_at

        user.soft_delete()
        user.refresh_from_db()

        self.assertEqual(user.deleted_at, original_deleted_at)


class EmailVerificationModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="reader@example.com",
            password="safe-test-password",
        )

    def test_email_verification_stores_hash_and_expiration(self):
        expires_at = timezone.now() + timedelta(minutes=10)

        verification = EmailVerification.objects.create(
            user=self.user,
            token_hash="a" * 64,
            expires_at=expires_at,
        )

        self.assertEqual(verification.user, self.user)
        self.assertEqual(verification.token_hash, "a" * 64)
        self.assertEqual(verification.expires_at, expires_at)
        self.assertIsNone(verification.verified_at)
        self.assertIsNotNone(verification.created_at)

    def test_deleting_user_deletes_related_verification_records(self):
        EmailVerification.objects.create(
            user=self.user,
            token_hash="b" * 64,
            expires_at=timezone.now() + timedelta(minutes=10),
        )

        self.user.delete()

        self.assertEqual(EmailVerification.objects.count(), 0)


class LoginAttemptModelTests(TestCase):
    def test_login_attempt_defaults_and_email_identifier(self):
        attempt = LoginAttempt.objects.create(
            normalized_email="reader@example.com",
        )

        self.assertEqual(attempt.normalized_email, "reader@example.com")
        self.assertEqual(attempt.failed_attempts, 0)
        self.assertIsNone(attempt.locked_until)
        self.assertIsNotNone(attempt.updated_at)

    def test_normalized_email_must_be_unique(self):
        LoginAttempt.objects.create(
            normalized_email="reader@example.com",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                LoginAttempt.objects.create(
                    normalized_email="reader@example.com",
                )


class AuthenticationViewTests(TestCase):
    def setUp(self):
        from rest_framework.test import APIClient

        self.client = APIClient()
        self.password = "Valid-test-password-2026!"
        self.user = User.objects.create_user(
            email="reader@example.com",
            password=self.password,
            is_active=True,
        )

    def test_failed_logins_increment_and_lock_after_five_attempts(self):
        url = "/api/v1/auth/login/"

        for expected_attempts in range(1, 6):
            response = self.client.post(
                url,
                {"email": "reader@example.com", "password": "wrong-password"},
                format="json",
            )
            self.assertEqual(response.status_code, 401)
            attempt = LoginAttempt.objects.get(normalized_email="reader@example.com")
            self.assertEqual(attempt.failed_attempts, expected_attempts)

        locked_until = attempt.locked_until
        self.assertIsNotNone(locked_until)

        response = self.client.post(
            url,
            {"email": "reader@example.com", "password": self.password},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        attempt.refresh_from_db()
        self.assertEqual(attempt.failed_attempts, 5)
        self.assertEqual(attempt.locked_until, locked_until)

    def test_successful_login_resets_failed_attempts(self):
        LoginAttempt.objects.create(
            normalized_email="reader@example.com",
            failed_attempts=3,
        )

        response = self.client.post(
            "/api/v1/auth/login/",
            {"email": "reader@example.com", "password": self.password},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        attempt = LoginAttempt.objects.get(normalized_email="reader@example.com")
        self.assertEqual(attempt.failed_attempts, 0)
        self.assertIsNone(attempt.locked_until)
        self.assertIn("access", response.data["result"][0]["data"])

    def test_verification_token_can_only_be_used_once(self):
        raw_token = "single-use-verification-token"
        verification = EmailVerification.objects.create(
            user=self.user,
            token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
            expires_at=timezone.now() + timedelta(minutes=10),
        )
        self.user.is_active = False
        self.user.save(update_fields=("is_active",))

        first_response = self.client.get(
            "/api/v1/auth/verify-email/",
            {"token": raw_token},
        )
        second_response = self.client.get(
            "/api/v1/auth/verify-email/",
            {"token": raw_token},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 400)
        verification.refresh_from_db()
        self.user.refresh_from_db()
        self.assertIsNotNone(verification.verified_at)
        self.assertTrue(self.user.is_active)

class RegisteredDeviceModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="device-owner@example.com",
            password="safe-test-password",
        )

    def test_registered_device_stores_approved_fields(self):
        from users.models import RegisteredDevice

        device = RegisteredDevice.objects.create(
            user=self.user,
            device_identifier="android-device-001",
            device_name="Pixel phone",
            device_type="android",
        )

        self.assertEqual(device.user, self.user)
        self.assertEqual(device.device_identifier, "android-device-001")
        self.assertEqual(device.device_name, "Pixel phone")
        self.assertEqual(device.device_type, "android")
        self.assertIsNotNone(device.registered_at)
        self.assertEqual(device._meta.db_table, "registered_device")

    def test_device_identifier_must_be_unique_per_user(self):
        from users.models import RegisteredDevice

        RegisteredDevice.objects.create(
            user=self.user,
            device_identifier="android-device-001",
            device_name="First phone",
            device_type="android",
        )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                RegisteredDevice.objects.create(
                    user=self.user,
                    device_identifier="android-device-001",
                    device_name="Duplicate phone",
                    device_type="android",
                )

    def test_different_users_can_register_same_device_identifier(self):
        from users.models import RegisteredDevice

        other_user = User.objects.create_user(
            email="another-owner@example.com",
            password="safe-test-password",
        )

        first = RegisteredDevice.objects.create(
            user=self.user,
            device_identifier="shared-test-identifier",
            device_name="First phone",
            device_type="android",
        )
        second = RegisteredDevice.objects.create(
            user=other_user,
            device_identifier="shared-test-identifier",
            device_name="Second phone",
            device_type="android",
        )

        self.assertNotEqual(first.pk, second.pk)



class DeviceRegistrationAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="device-api@example.com",
            password="safe-test-password",
            is_active=True,
        )
        self.client = APIClient()
        access = RefreshToken.for_user(self.user).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        self.url = "/api/v1/users/devices/register/"

    @staticmethod
    def payload(identifier="android-device-001", name="Android phone"):
        return {
            "device_identifier": identifier,
            "device_name": name,
            "device_type": "android",
        }

    def test_authenticated_user_can_register_device(self):
        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(RegisteredDevice.objects.filter(user=self.user).count(), 1)
        self.assertEqual(
            response.data["result"][0]["data"]["device_identifier"],
            "android-device-001",
        )

    def test_registration_is_idempotent_for_same_device(self):
        first = self.client.post(self.url, self.payload(), format="json")
        second = self.client.post(
            self.url,
            self.payload(name="Updated phone name"),
            format="json",
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(RegisteredDevice.objects.filter(user=self.user).count(), 1)
        self.assertEqual(
            RegisteredDevice.objects.get(user=self.user).device_name,
            "Updated phone name",
        )

    def test_sixth_device_is_rejected_without_removing_existing_devices(self):
        for index in range(1, 6):
            response = self.client.post(
                self.url,
                self.payload(
                    identifier=f"android-device-{index}",
                    name=f"Android phone {index}",
                ),
                format="json",
            )
            self.assertEqual(response.status_code, 201)

        response = self.client.post(
            self.url,
            self.payload(identifier="android-device-006", name="Sixth phone"),
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.data["result"][0]["code"], "DEVICE_LIMIT_REACHED")
        self.assertEqual(RegisteredDevice.objects.filter(user=self.user).count(), 5)

    def test_registration_requires_authentication(self):
        self.client.credentials()
        response = self.client.post(self.url, self.payload(), format="json")

        self.assertEqual(response.status_code, 401)

    def test_invalid_registration_data_is_rejected(self):
        response = self.client.post(
            self.url,
            {"device_identifier": "android-device-001"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(RegisteredDevice.objects.filter(user=self.user).count(), 0)

    def test_user_can_list_only_their_own_registered_devices(self):
        RegisteredDevice.objects.create(
            user=self.user,
            device_identifier="my-device",
            device_name="My phone",
            device_type="android",
        )
        other_user = User.objects.create_user(
            email="other-device-owner@example.com",
            password="safe-test-password",
            is_active=True,
        )
        RegisteredDevice.objects.create(
            user=other_user,
            device_identifier="other-device",
            device_name="Other phone",
            device_type="android",
        )

        response = self.client.get("/api/v1/users/devices/")

        self.assertEqual(response.status_code, 200)
        data = response.data["result"][0]["data"]
        self.assertEqual(data["device_count"], 1)
        self.assertEqual(data["device_limit"], 5)
        self.assertEqual(data["devices"][0]["device_identifier"], "my-device")

    def test_device_listing_requires_authentication(self):
        self.client.credentials()

        response = self.client.get("/api/v1/users/devices/")

        self.assertEqual(response.status_code, 401)

    def test_user_with_no_registered_devices_gets_empty_list(self):
        response = self.client.get("/api/v1/users/devices/")

        self.assertEqual(response.status_code, 200)
        data = response.data["result"][0]["data"]
        self.assertEqual(data["devices"], [])
        self.assertEqual(data["device_count"], 0)
        self.assertEqual(data["device_limit"], 5)




class DeviceLogoutAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="device-logout@example.com",
            password="safe-test-password",
            is_active=True,
        )
        self.other_user = User.objects.create_user(
            email="other-logout@example.com",
            password="safe-test-password",
            is_active=True,
        )
        access = RefreshToken.for_user(self.user).access_token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access}")
        self.device = RegisteredDevice.objects.create(
            user=self.user,
            device_identifier="logout-device-001",
            device_name="Android phone",
            device_type="android",
        )
        self.url = f"/api/v1/users/devices/{self.device.pk}/logout/"

    def test_successful_logout_deletes_registered_device(self):
        response = self.client.post(
            self.url,
            {"cleanup_confirmed": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            RegisteredDevice.objects.filter(pk=self.device.pk).exists()
        )
        self.assertTrue(response.data["result"][0]["data"]["logged_out"])

    def test_repeating_successful_logout_returns_success(self):
        first_response = self.client.post(
            self.url,
            {"cleanup_confirmed": True},
            format="json",
        )
        retry_response = self.client.post(
            self.url,
            {"cleanup_confirmed": True},
            format="json",
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(retry_response.status_code, 200)
        self.assertTrue(retry_response.data["result"][0]["data"]["logged_out"])
        self.assertFalse(
            RegisteredDevice.objects.filter(pk=self.device.pk).exists()
        )

    def test_logout_of_never_registered_device_returns_success(self):
        response = self.client.post(
            "/api/v1/users/devices/999999/logout/",
            {"cleanup_confirmed": True},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["result"][0]["data"]["logged_out"])

    def test_logout_does_not_delete_another_users_device(self):
        other_device = RegisteredDevice.objects.create(
            user=self.other_user,
            device_identifier="other-device-001",
            device_name="Other phone",
            device_type="android",
        )

        response = self.client.post(
            f"/api/v1/users/devices/{other_device.pk}/logout/",
            {"cleanup_confirmed": True},
            format="json",
        )

        self.assertEqual(response.status_code, 404)
        self.assertTrue(
            RegisteredDevice.objects.filter(pk=other_device.pk).exists()
        )

    def test_logout_is_rejected_when_cleanup_was_not_confirmed(self):
        response = self.client.post(
            self.url,
            {"cleanup_confirmed": False},
            format="json",
        )

        self.assertEqual(response.status_code, 409)
        self.assertTrue(
            RegisteredDevice.objects.filter(pk=self.device.pk).exists()
        )

    def test_logout_requires_cleanup_confirmation_field(self):
        response = self.client.post(self.url, {}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertTrue(
            RegisteredDevice.objects.filter(pk=self.device.pk).exists()
        )

    def test_device_can_register_again_after_successful_logout(self):
        logout_response = self.client.post(
            self.url,
            {"cleanup_confirmed": True},
            format="json",
        )
        register_response = self.client.post(
            "/api/v1/users/devices/register/",
            {
                "device_identifier": "logout-device-001",
                "device_name": "Android phone",
                "device_type": "android",
            },
            format="json",
        )

        self.assertEqual(logout_response.status_code, 200)
        self.assertEqual(register_response.status_code, 201)
        self.assertEqual(
            RegisteredDevice.objects.filter(
                user=self.user,
                device_identifier="logout-device-001",
            ).count(),
            1,
        )

    def test_logout_requires_authentication(self):
        self.client.credentials()

        response = self.client.post(
            self.url,
            {"cleanup_confirmed": True},
            format="json",
        )

        self.assertEqual(response.status_code, 401)
        self.assertTrue(
            RegisteredDevice.objects.filter(pk=self.device.pk).exists()
        )
