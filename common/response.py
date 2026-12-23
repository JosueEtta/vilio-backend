from typing import Any

from rest_framework import status
from rest_framework.response import Response


def api_response(
    success: bool,
    result: Any = None,
    status_code: int = status.HTTP_200_OK,
) -> Response:
    """
    Build a response using Vilio's approved API response envelope.

    A single result item is wrapped in a list so the response structure
    remains consistent for both single objects and collections.
    """
    if result is None:
        result = []

    if not isinstance(result, list):
        result = [result]

    return Response(
        {
            "status": {
                "success": success,
            },
            "result": result,
        },
        status=status_code,
    )


def success_response(
    result: Any = None,
    status_code: int = status.HTTP_200_OK,
) -> Response:
    """Build a successful Vilio API response."""
    return api_response(
        success=True,
        result=result,
        status_code=status_code,
    )


def error_response(
    result: Any = None,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    """Build a failed Vilio API response."""
    return api_response(
        success=False,
        result=result,
        status_code=status_code,
    )
