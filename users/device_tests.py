from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from users.models import RegisteredDevice

User = get_user_model()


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
        self.url = "/api/drm/devices/register/"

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
