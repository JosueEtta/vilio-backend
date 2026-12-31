from django.db import models
from django.db.models.functions import Lower


class Category(models.Model):
    """A normalized category available for classifying book editions."""

    name = models.CharField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "book_category"
        ordering = ("name",)
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="books_category_name_ci_unique",
            ),
        ]

    def save(self, *args, **kwargs):
        self.name = " ".join(self.name.split())
        return super().save(*args, **kwargs)

    def __str__(self):
        return self.name
