from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from drf_spectacular.utils import OpenApiExample, extend_schema

from common.response import success_response


health_response_schema = serializers.Serializer(
    {
        "status": serializers.CharField(),
        "result": serializers.ListField(
            child=serializers.DictField(
                child=serializers.JSONField(),
            )
        ),
    }
)


@extend_schema(
    operation_id="health_check",
    summary="Check API availability",
    description="A public endpoint that confirms the Vilio API is running.",
    responses={200: health_response_schema},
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
        )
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
