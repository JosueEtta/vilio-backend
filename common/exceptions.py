import logging
from collections.abc import Mapping

from rest_framework import exceptions, status
from rest_framework.views import exception_handler as drf_exception_handler

from common.error_codes import ErrorCode
from common.response import error_response

logger = logging.getLogger(__name__)


def _error_messages(detail, field=None):
    """Flatten DRF error details into readable message entries."""
    messages = []

    if isinstance(detail, Mapping):
        for key, value in detail.items():
            nested_field = f"{field}.{key}" if field else str(key)
            messages.extend(_error_messages(value, nested_field))
    elif isinstance(detail, (list, tuple)):
        for value in detail:
            messages.extend(_error_messages(value, field))
    else:
        item = {"message": str(detail)}
        if field:
            item["field"] = field
        messages.append(item)

    return messages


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
    """
    Return API exceptions in Vilio's standard response envelope.

    Unexpected exceptions are logged server-side and receive a generic 500
    response so internal implementation details are not exposed to clients.
    """
    response = drf_exception_handler(exc, context)

    if response is None:
        logger.error(
            "Unhandled exception while processing an API request",
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        return error_response(
            {"message": "An unexpected server error occurred."},
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            error_code=ErrorCode.INTERNAL_ERROR,
        )

    return error_response(
        _error_messages(response.data),
        status_code=response.status_code,
        error_code=_error_code(exc, response),
    )
