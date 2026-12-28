import hashlib
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import authenticate, get_user_model
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from common.error_codes import ErrorCode
from common.response import error_response, success_response
from users.models import EmailVerification, LoginAttempt
from users.serializers import (
    EmailSerializer,
    LoginSerializer,
    RegistrationSerializer,
)

User = get_user_model()
VERIFICATION_TTL = timedelta(minutes=10)
LOGIN_FAILURE_LIMIT = 5
LOGIN_LOCK_DURATION = timedelta(minutes=1)


def _token_hash(token):
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_verification_email(user, raw_token):
    verification_url = (
        f"{settings.VILIO_EMAIL_VERIFICATION_URL.rstrip('/')}"
        f"?{urlencode({'token': raw_token})}"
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
