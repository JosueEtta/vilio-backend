from rest_framework import serializers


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
