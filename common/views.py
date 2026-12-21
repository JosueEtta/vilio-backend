from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny

from common.response import api_response


@api_view(["GET"])
@permission_classes([AllowAny])
def health_check(request):
    return api_response(
        success=True,
        result=[
            {
                "message": "Vilio API is running"
            }
        ],
        status_code=200
    )