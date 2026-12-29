from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.db import models
from django.db.models.functions import Lower
from django.utils import timezone


class UserManager(BaseUserManager):
    """Create Vilio users with normalized, case-insensitive email identifiers."""

    use_in_migrations = True

    @staticmethod
    def normalize_email_address(email):
        if not email:
            raise ValueError("An email address is required.")
        return email.strip().lower()

    def get_by_natural_key(self, email):
        return self.get(email__iexact=self.normalize_email_address(email))

    def create_user(self, email, password=None, **extra_fields):
        email = self.normalize_email_address(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("A superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("A superuser must have is_superuser=True.")

        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Vilio account; author capability is independent of admin permissions."""

    email = models.EmailField(unique=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(
        default=False,
        help_text="Allows access to Django's administration site.",
    )
    is_author = models.BooleanField(
        default=False,
        help_text="Whether this account can publish and manage books.",
    )
    deleted_at = models.DateTimeField(null=True, blank=True)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = UserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        db_table = "auth_user"
        ordering = ("email",)
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="users_user_email_ci_unique",
            ),
        ]

    def __str__(self):
        return self.email

    def save(self, *args, **kwargs):
        self.email = UserManager.normalize_email_address(self.email)
        if self.pk:
            original_email = (
                type(self).objects.filter(pk=self.pk)
                .values_list("email", flat=True)
                .first()
            )
            if original_email is not None and original_email != self.email:
                raise ValueError("A Vilio account email address cannot be changed.")
        return super().save(*args, **kwargs)

    def soft_delete(self):
        """Disable the account while preserving its row and historical relations."""
        if self.deleted_at is None:
            self.deleted_at = timezone.now()
        self.is_active = False
        self.save(update_fields=("deleted_at", "is_active"))


class EmailVerification(models.Model):
    """Stores a hashed email verification token and its validity period."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="email_verifications",
    )
    token_hash = models.CharField(max_length=64)
    expires_at = models.DateTimeField()
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class LoginAttempt(models.Model):
    """Tracks consecutive failed login attempts for a normalized email."""

    normalized_email = models.EmailField(max_length=254, unique=True)
    failed_attempts = models.PositiveIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

class RegisteredDevice(models.Model):
    """A mobile device registered to a Vilio user account."""

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="registered_devices",
    )
    device_identifier = models.CharField(max_length=255)
    device_name = models.CharField(max_length=255)
    device_type = models.CharField(max_length=30)
    registered_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "registered_device"
        ordering = ("registered_at",)
        constraints = [
            models.UniqueConstraint(
                fields=("user", "device_identifier"),
                name="users_device_user_identifier_unique",
            ),
        ]

    def __str__(self):
        return f"{self.device_name} ({self.user.email})"

