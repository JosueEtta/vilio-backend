from typing import Any

from rest_framework import status
from rest_framework.response import Response


def success_response(
    message: str,
    data: Any = None,
    status_code: int = status.HTTP_200_OK,
) -> Response:
    """Build a successful response using Vilio's approved API envelope."""
    return Response(
        {
            "status": "success",
            "result": [
                {
                    "message": message,
                    "data": {} if data is None else data,
                }
            ],
        },
        status=status_code,
    )


def error_response(
    message: str,
    error_code: str,
    details: Any = None,
    status_code: int = status.HTTP_400_BAD_REQUEST,
) -> Response:
    """Build a failed response using Vilio's approved API envelope."""
    return Response(
        {
            "status": "failure",
            "result": [
                {
                    "message": message,
                    "code": error_code,
                    "details": {} if details is None else details,
                }
            ],
        },
        status=status_code,
    )
