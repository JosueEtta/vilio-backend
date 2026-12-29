from django.contrib.auth import get_user_model
from django.db import transaction
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.views import APIView

from common.error_codes import ErrorCode
from common.response import error_response, success_response
from users.models import RegisteredDevice
from users.serializers import (
    DeviceLogoutConfirmationSerializer,
    DeviceRegistrationSerializer,
)

User = get_user_model()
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

        device = RegisteredDevice.objects.filter(
            pk=device_id,
            user=request.user,
        ).first()
        if device is None:
            return error_response(
                "The registered device was not found.",
                ErrorCode.DEVICE_NOT_REGISTERED,
                status_code=status.HTTP_404_NOT_FOUND,
            )

        device.delete()

        return success_response(
            "Device logout confirmed and registration removed.",
            {"device_id": device_id, "logged_out": True},
        )
