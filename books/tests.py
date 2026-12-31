from django.test import TestCase
from rest_framework.test import APITestCase

from books.models import Category
from users.models import User


class CategoryModelTests(TestCase):
    def test_category_name_is_trimmed_and_internal_whitespace_is_collapsed(self):
        category = Category.objects.create(name="  Science   Fiction  ")

        self.assertEqual(category.name, "Science Fiction")

    def test_category_names_are_case_insensitively_unique(self):
        Category.objects.create(name="Science Fiction")

        from django.db import IntegrityError, transaction

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Category.objects.create(name="science fiction")


class CategoryAPITests(APITestCase):
    list_url = "/api/v1/categories/"

    def setUp(self):
        self.reader = User.objects.create_user(
            email="category-reader@example.com",
            password="safe-test-password",
            is_active=True,
        )
        self.admin = User.objects.create_superuser(
            email="category-admin@example.com",
            password="safe-test-password",
        )

    def test_category_list_is_public_and_uses_vilio_pagination(self):
        Category.objects.create(name="Science Fiction")

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, 200)
        data = response.data["result"][0]["data"]
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["items"][0]["name"], "Science Fiction")
        self.assertIn("next", data)
        self.assertIn("previous", data)

    def test_category_list_supports_search(self):
        Category.objects.create(name="Science Fiction")
        Category.objects.create(name="History")

        response = self.client.get(self.list_url, {"search": "science"})

        self.assertEqual(response.status_code, 200)
        items = response.data["result"][0]["data"]["items"]
        self.assertEqual([item["name"] for item in items], ["Science Fiction"])

    def test_reader_cannot_create_category(self):
        self.client.force_authenticate(user=self.reader)

        response = self.client.post(
            self.list_url,
            {"name": "Science Fiction"},
            format="json",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(Category.objects.exists())

    def test_admin_can_create_category(self):
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.list_url,
            {"name": "  Science   Fiction  "},
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            response.data["result"][0]["data"]["name"],
            "Science Fiction",
        )

    def test_duplicate_category_name_is_rejected(self):
        Category.objects.create(name="Science Fiction")
        self.client.force_authenticate(user=self.admin)

        response = self.client.post(
            self.list_url,
            {"name": "science fiction"},
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(Category.objects.count(), 1)

    def test_admin_can_rename_category(self):
        category = Category.objects.create(name="History")
        self.client.force_authenticate(user=self.admin)

        response = self.client.patch(
            f"{self.list_url}{category.pk}/",
            {"name": "World History"},
            format="json",
        )

        self.assertEqual(response.status_code, 200)
        category.refresh_from_db()
        self.assertEqual(category.name, "World History")

    def test_reader_cannot_rename_or_delete_category(self):
        category = Category.objects.create(name="History")
        self.client.force_authenticate(user=self.reader)

        rename_response = self.client.patch(
            f"{self.list_url}{category.pk}/",
            {"name": "World History"},
            format="json",
        )
        delete_response = self.client.delete(
            f"{self.list_url}{category.pk}/",
        )

        self.assertEqual(rename_response.status_code, 403)
        self.assertEqual(delete_response.status_code, 403)
        self.assertTrue(Category.objects.filter(pk=category.pk).exists())

    def test_admin_can_delete_unreferenced_category(self):
        category = Category.objects.create(name="History")
        self.client.force_authenticate(user=self.admin)

        response = self.client.delete(f"{self.list_url}{category.pk}/")

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Category.objects.filter(pk=category.pk).exists())
