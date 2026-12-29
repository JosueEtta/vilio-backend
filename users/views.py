import hashlib
import secrets
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from common.error_codes import ErrorCode
from common.response import error_response, success_response
from users.models import EmailVerification, LoginAttempt, RegisteredDevice
from users.serializers import (
    EmailSerializer,
    LoginSerializer,
    RegistrationSerializer,
    DeviceLogoutConfirmationSerializer,
    DeviceRegistrationSerializer,
)

User = get_user_model()
VERIFICATION_TTL = timedelta(minutes=10)
LOGIN_FAILURE_LIMIT = 5
LOGIN_LOCK_DURATION = timedelta(minutes=1)


def _token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_verification_email(user, raw_token):
    verification_url = (
        f"{settings.VILIO_API_URL.rstrip('/')}/api/auth/verify-email/"
        f"?token={raw_token}"
    )
    send_mail(
        subject="Verify your Vilio email address",
        message=(
            "Welcome to Vilio. Verify your email address using this link "
            f"within 10 minutes:\n\n{verification_url}"
        ),
        from_email=settings.DEFAULT_FROM_EMAIL,
        recipient_list=[user.email],
        fail_silently=False,
    )


def _issue_verification(user):
    raw_token = secrets.token_urlsafe(32)
    EmailVerification.objects.filter(
        user=user,
        verified_at__isnull=True,
    ).delete()
    EmailVerification.objects.create(
        user=user,
        token_hash=_token_hash(raw_token),
        expires_at=timezone.now() + VERIFICATION_TTL,
    )
    _send_verification_email(user, raw_token)


class RegistrationView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "registration"

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        _issue_verification(user)
        return success_response(
            "Account created. Check your email to verify your account.",
            status_code=status.HTTP_201_CREATED,
        )


class ResendVerificationView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "email_verification"

    def post(self, request):
        serializer = EmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email_address(serializer.validated_data["email"])
        user = User.objects.filter(email__iexact=email, deleted_at__isnull=True).first()

        if user and not user.is_active:
            _issue_verification(user)

        return success_response(
            "If the account can be verified, a verification email will be sent."
        )


class VerifyEmailView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "email_verification"

    def get(self, request):
        token = request.query_params.get("token", "")
        if not token:
            return error_response(
                "The verification link is invalid or has expired.",
                ErrorCode.INVALID_STATE_TRANSITION,
                status_code=status.HTTP_400_BAD_REQUEST,
            )

        # Keep the lookup, validity check, and consumption in one transaction.
        # The row lock makes concurrent requests wait; after the first request
        # commits, the next request no longer matches verified_at__isnull=True.
        with transaction.atomic():
            verification = (
                EmailVerification.objects.select_for_update()
                .select_related("user")
                .filter(
                    token_hash=_token_hash(token),
                    verified_at__isnull=True,
                    expires_at__gt=timezone.now(),
                    user__deleted_at__isnull=True,
                )
                .first()
            )
            if verification is None:
                return error_response(
                    "The verification link is invalid or has expired.",
                    ErrorCode.INVALID_STATE_TRANSITION,
                    status_code=status.HTTP_400_BAD_REQUEST,
                )

            verification.verified_at = timezone.now()
            verification.save(update_fields=("verified_at",))
            verification.user.is_active = True
            verification.user.save(update_fields=("is_active",))

        return success_response("Your email address has been verified.")


class LoginView(APIView):
    permission_classes = (AllowAny,)
    throttle_classes = (ScopedRateThrottle,)
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = User.objects.normalize_email_address(serializer.validated_data["email"])
        password = serializer.validated_data["password"]

        # Lock and keep the entire login-attempt decision in one transaction.
        # This prevents simultaneous requests from reading and overwriting the
        # same failed_attempts value.
        with transaction.atomic():
            attempt, _ = LoginAttempt.objects.select_for_update().get_or_create(
                normalized_email=email,
            )
            now = timezone.now()
            if attempt.locked_until and attempt.locked_until > now:
                return error_response(
                    "Invalid email or password.",
                    ErrorCode.INVALID_CREDENTIALS,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )

            user = authenticate(request=request, email=email, password=password)
            if user is None:
                attempt.failed_attempts += 1
                if attempt.failed_attempts >= LOGIN_FAILURE_LIMIT:
                    attempt.locked_until = now + LOGIN_LOCK_DURATION
                attempt.save(
                    update_fields=("failed_attempts", "locked_until", "updated_at")
                )
                return error_response(
                    "Invalid email or password.",
                    ErrorCode.INVALID_CREDENTIALS,
                    status_code=status.HTTP_401_UNAUTHORIZED,
                )

            if user.deleted_at is not None or not user.is_active:
                return error_response(
                    "This account is not available for login.",
                    ErrorCode.ACCOUNT_NOT_VERIFIED,
                    status_code=status.HTTP_403_FORBIDDEN,
                )

            attempt.failed_attempts = 0
            attempt.locked_until = None
            attempt.save(
                update_fields=("failed_attempts", "locked_until", "updated_at")
            )

            refresh = RefreshToken.for_user(user)

        return success_response(
            "Login successful.",
            {
                "access": str(refresh.access_token),
                "refresh": str(refresh),
                "user": {
                    "id": user.pk,
                    "email": user.email,
                    "first_name": user.first_name,
                    "last_name": user.last_name,
                    "is_author": user.is_author,
                },
            },
        )


MAX_REGISTERED_DEVICES = 5


class DeviceRegistrationView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request):
        serializer = DeviceRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data

        # Lock the account row to serialize concurrent registrations per user.
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=request.user.pk)
            device = RegisteredDevice.objects.filter(
                user=user,
                device_identifier=values["device_identifier"],
            ).first()

            if device is not None:
                changed_fields = []
                for field in ("device_name", "device_type"):
                    if getattr(device, field) != values[field]:
                        setattr(device, field, values[field])
                        changed_fields.append(field)
                if changed_fields:
                    device.save(update_fields=changed_fields)

                return success_response(
                    "Device is already registered.",
                    {
                        "id": device.pk,
                        "device_identifier": device.device_identifier,
                        "device_name": device.device_name,
                        "device_type": device.device_type,
                        "registered_at": device.registered_at,
                    },
                )

            if RegisteredDevice.objects.filter(user=user).count() >= MAX_REGISTERED_DEVICES:
                return error_response(
                    "This account has reached the maximum of five registered devices.",
                    ErrorCode.DEVICE_LIMIT_REACHED,
                    details={"maximum_devices": MAX_REGISTERED_DEVICES},
                    status_code=status.HTTP_409_CONFLICT,
                )

            device = RegisteredDevice.objects.create(user=user, **values)

        return success_response(
            "Device registered successfully.",
            {
                "id": device.pk,
                "device_identifier": device.device_identifier,
                "device_name": device.device_name,
                "device_type": device.device_type,
                "registered_at": device.registered_at,
            },
            status_code=status.HTTP_201_CREATED,
        )


class RegisteredDeviceListView(APIView):
    permission_classes = (IsAuthenticated,)

    def get(self, request):
        devices = RegisteredDevice.objects.filter(user=request.user).order_by(
            "registered_at", "pk"
        )
        device_data = [
            {
                "id": device.pk,
                "device_identifier": device.device_identifier,
                "device_name": device.device_name,
                "device_type": device.device_type,
                "registered_at": device.registered_at,
            }
            for device in devices
        ]

        return success_response(
            "Registered devices retrieved successfully.",
            {
                "devices": device_data,
                "device_count": len(device_data),
                "device_limit": MAX_REGISTERED_DEVICES,
            },
        )


class DeviceLogoutView(APIView):
    permission_classes = (IsAuthenticated,)

    def post(self, request, device_id):
        serializer = DeviceLogoutConfirmationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        if not serializer.validated_data["cleanup_confirmed"]:
            return error_response(
                "Device cleanup must be completed before logout can be confirmed.",
                ErrorCode.FILE_PROTECTION_FAILED,
                details={"cleanup_confirmed": False},
                status_code=status.HTTP_409_CONFLICT,
            )

        # A missing device is treated as an already-completed logout so a
        # retry after a lost response is safe. If the ID still exists but
        # belongs to another user, preserve the ownership check and reject it.
        with transaction.atomic():
            device = (
                RegisteredDevice.objects.select_for_update()
                .filter(pk=device_id)
                .first()
            )

            if device is not None and device.user_id != request.user.pk:
                return error_response(
                    "The registered device was not found.",
                    ErrorCode.DEVICE_NOT_REGISTERED,
                    status_code=status.HTTP_404_NOT_FOUND,
                )

            if device is not None:
                device.delete()

        return success_response(
            "Device logout confirmed.",
            {"device_id": device_id, "logged_out": True},
        )
