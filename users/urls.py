from django.urls import path
from rest_framework_simplejwt.serializers import TokenRefreshSerializer

from users.views import (
    LoginView,
    RegistrationView,
    ResendVerificationView,
    VerifyEmailView,
)
from common.response import error_response, success_response
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView


class TokenRefreshView(APIView):
    permission_classes = (AllowAny,)

    def post(self, request):
        serializer = TokenRefreshSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return success_response("Token refreshed successfully.", serializer.validated_data)


urlpatterns = [
    path("register/", RegistrationView.as_view(), name="register"),
    path("login/", LoginView.as_view(), name="login"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("verify-email/", VerifyEmailView.as_view(), name="verify-email"),
    path("resend-verification/", ResendVerificationView.as_view(), name="resend-verification"),
]
