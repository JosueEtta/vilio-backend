from typing import Any

from rest_framework import status
from rest_framework.response import Response

from common.error_codes import ErrorCode


def api_response(
    success: bool,
    result: Any = None,
    status_code: int = status.HTTP_200_OK,
    error_code: str | None = None,
) -> Response:
    """
    Build a response using Vilio's approved API response envelope.

    Successful responses contain status.success and result.
    Failed responses also contain a machine-readable status.code.
    """
    if result is None:
        result = []

    if not isinstance(result, list):
        result = [result]

    response_status = {"success": success}
    if not success:
        response_status["code"] = error_code or ErrorCode.INTERNAL_ERROR

    return Response(
        {
            "status": response_status,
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
    error_code: str = ErrorCode.INTERNAL_ERROR,
) -> Response:
    """Build a failed Vilio API response with a machine-readable error code."""
    return api_response(
        success=False,
        result=result,
        status_code=status_code,
        error_code=error_code,
    )
