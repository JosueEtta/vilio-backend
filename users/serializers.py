from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
        validators=[validate_password],
    )

    class Meta:
        model = User
        fields = ("email", "password", "first_name", "last_name")
        extra_kwargs = {
            "email": {"required": True},
            "first_name": {"required": False, "allow_blank": True},
            "last_name": {"required": False, "allow_blank": True},
        }

    def validate_email(self, value):
        normalized_email = User.objects.normalize_email_address(value)
        if User.objects.filter(email__iexact=normalized_email).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return normalized_email

    def create(self, validated_data):
        password = validated_data.pop("password")
        return User.objects.create_user(
            password=password,
            is_active=False,
            **validated_data,
        )


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(
        write_only=True,
        trim_whitespace=False,
    )


class EmailSerializer(serializers.Serializer):
    email = serializers.EmailField()


class EmailVerificationSerializer(serializers.Serializer):
    token = serializers.CharField(trim_whitespace=True)


class DeviceRegistrationSerializer(serializers.Serializer):
    device_identifier = serializers.CharField(max_length=255, trim_whitespace=True)
    device_name = serializers.CharField(max_length=255, trim_whitespace=True)
    device_type = serializers.CharField(max_length=30, trim_whitespace=True)

    def validate_device_identifier(self, value):
        if not value:
            raise serializers.ValidationError("A device identifier is required.")
        return value

    def validate_device_name(self, value):
        if not value:
            raise serializers.ValidationError("A device name is required.")
        return value

    def validate_device_type(self, value):
        if not value:
            raise serializers.ValidationError("A device type is required.")
        return value


class DeviceLogoutConfirmationSerializer(serializers.Serializer):
    cleanup_confirmed = serializers.BooleanField(required=True)
