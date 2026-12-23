import logging
from collections.abc import Mapping

from rest_framework import exceptions, status
from rest_framework.views import exception_handler as drf_exception_handler

from common.error_codes import ErrorCode
from common.response import error_response

logger = logging.getLogger(__name__)


def _normalize_details(detail):
    """Convert nested DRF error details into ordinary JSON-compatible values."""
    if isinstance(detail, Mapping):
        return {
            str(key): _normalize_details(value)
            for key, value in detail.items()
        }
    if isinstance(detail, (list, tuple)):
        return [_normalize_details(value) for value in detail]
    return str(detail)


def _error_code(exc, response):
    """Map known DRF exceptions to stable Vilio error codes."""
    if isinstance(exc, exceptions.ValidationError):
        return ErrorCode.VALIDATION_ERROR
    if isinstance(exc, (exceptions.NotAuthenticated, exceptions.AuthenticationFailed)):
        return ErrorCode.AUTHENTICATION_REQUIRED
    if isinstance(exc, exceptions.PermissionDenied):
        return ErrorCode.PERMISSION_DENIED
    if isinstance(exc, exceptions.NotFound):
        return ErrorCode.RESOURCE_NOT_FOUND
    if isinstance(exc, exceptions.MethodNotAllowed):
        return ErrorCode.METHOD_NOT_ALLOWED
    if isinstance(exc, exceptions.UnsupportedMediaType):
        return ErrorCode.UNSUPPORTED_MEDIA_TYPE
    if isinstance(exc, exceptions.Throttled):
        return ErrorCode.RATE_LIMITED
    if response.status_code == status.HTTP_409_CONFLICT:
        return ErrorCode.DUPLICATE_RESOURCE
    return ErrorCode.INTERNAL_ERROR


def vilio_exception_handler(exc, context):
    """Format handled and unexpected API exceptions using Vilio's response contract."""
    response = drf_exception_handler(exc, context)

    if response is None:
        logger.error(
            "Unhandled exception while processing an API request",
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return error_response(
            message="An unexpected server error occurred.",
            error_code=ErrorCode.INTERNAL_ERROR,
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    if isinstance(exc, exceptions.ValidationError):
        message = "The submitted data is invalid."
        details = _normalize_details(response.data)
    else:
        raw_detail = response.data.get("detail") if isinstance(response.data, Mapping) else None
        message = str(raw_detail) if raw_detail is not None else "The request could not be completed."
        details = {}

    return error_response(
        message=message,
        error_code=_error_code(exc, response),
        details=details,
        status_code=response.status_code,
    )
