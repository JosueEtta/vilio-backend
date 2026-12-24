from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiExample, OpenApiResponse, extend_schema

from common.response import success_response


class HealthResultSerializer(serializers.Serializer):
    message = serializers.CharField()
    data = serializers.DictField(
        child=serializers.JSONField(),
        required=False,
    )


class HealthResponseSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["success"])
    result = HealthResultSerializer(many=True)


class ErrorResultSerializer(serializers.Serializer):
    message = serializers.CharField()
    code = serializers.CharField()
    details = serializers.DictField(
        child=serializers.JSONField(),
        required=False,
    )


class ErrorResponseSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["failure"])
    result = ErrorResultSerializer(many=True)


@extend_schema(
    operation_id="health_check",
    summary="Check API availability",
    description="A public endpoint that confirms the Vilio API is running.",
    responses={
        200: HealthResponseSerializer,
        500: OpenApiResponse(
            response=ErrorResponseSerializer,
            description="Unexpected server error in Vilio's standard error format.",
        ),
    },
    examples=[
        OpenApiExample(
            "Successful health check",
            value={
                "status": "success",
                "result": [
                    {
                        "message": "Vilio API is running.",
                        "data": {},
                    }
                ],
            },
            response_only=True,
            status_codes=["200"],
        ),
        OpenApiExample(
            "Unexpected server error",
            value={
                "status": "failure",
                "result": [
                    {
                        "message": "An unexpected server error occurred.",
                        "code": "INTERNAL_ERROR",
                        "details": {},
                    }
                ],
            },
            response_only=True,
            status_codes=["500"],
        ),
    ],
    tags=["System"],
)
@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return success_response(
        message="Vilio API is running.",
        data={},
    )
