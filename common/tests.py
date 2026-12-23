from django.test import SimpleTestCase
from rest_framework import exceptions, status

from common.error_codes import ALL_ERROR_CODES, ErrorCode
from common.exceptions import vilio_exception_handler
from common.response import error_response, success_response


class ApiResponseTests(SimpleTestCase):
    def test_success_response_uses_approved_envelope(self):
        response = success_response(
            message="Book retrieved successfully.",
            data={"id": 1, "title": "Learning Python"},
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "status": "success",
                "result": [
                    {
                        "message": "Book retrieved successfully.",
                        "data": {"id": 1, "title": "Learning Python"},
                    }
                ],
            },
        )

    def test_success_response_supports_list_data(self):
        response = success_response(
            message="Books retrieved successfully.",
            data=[{"id": 1}, {"id": 2}],
        )
        self.assertEqual(response.data["result"][0]["data"], [{"id": 1}, {"id": 2}])

    def test_success_response_defaults_data_to_empty_object(self):
        response = success_response(message="Request completed.")
        self.assertEqual(response.data["result"][0]["data"], {})

    def test_error_response_uses_approved_envelope(self):
        response = error_response(
            message="The submitted data is invalid.",
            error_code=ErrorCode.VALIDATION_ERROR,
            details={"email": ["Enter a valid email address."]},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

        self.assertEqual(
            response.data,
            {
                "status": "failure",
                "result": [
                    {
                        "message": "The submitted data is invalid.",
                        "code": ErrorCode.VALIDATION_ERROR,
                        "details": {"email": ["Enter a valid email address."]},
                    }
                ],
            },
        )

    def test_error_response_defaults_details_to_empty_object(self):
        response = error_response(
            message="Not found.",
            error_code=ErrorCode.RESOURCE_NOT_FOUND,
            status_code=status.HTTP_404_NOT_FOUND,
        )
        self.assertEqual(response.data["result"][0]["details"], {})

    def test_all_error_codes_are_unique(self):
        self.assertEqual(len(ALL_ERROR_CODES), len(set(ALL_ERROR_CODES)))


class VilioExceptionHandlerTests(SimpleTestCase):
    def test_validation_error_preserves_nested_field_details(self):
        response = vilio_exception_handler(
            exceptions.ValidationError(
                {
                    "email": ["Enter a valid email address."],
                    "password": ["This field is required."],
                }
            ),
            {},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["status"], "failure")
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.VALIDATION_ERROR)
        self.assertEqual(
            response.data["result"][0]["details"],
            {
                "email": ["Enter a valid email address."],
                "password": ["This field is required."],
            },
        )

    def test_nested_validation_error_is_normalized(self):
        response = vilio_exception_handler(
            exceptions.ValidationError(
                {"author": {"email": ["Enter a valid email address."]}}
            ),
            {},
        )
        self.assertEqual(
            response.data["result"][0]["details"],
            {"author": {"email": ["Enter a valid email address."]}},
        )

    def test_not_found_uses_resource_not_found_code(self):
        response = vilio_exception_handler(exceptions.NotFound(), {})
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.RESOURCE_NOT_FOUND)

    def test_permission_denied_uses_permission_code(self):
        response = vilio_exception_handler(exceptions.PermissionDenied(), {})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.PERMISSION_DENIED)

    def test_method_not_allowed_uses_method_code(self):
        response = vilio_exception_handler(exceptions.MethodNotAllowed("POST"), {})
        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.METHOD_NOT_ALLOWED)

    def test_unsupported_media_type_uses_media_type_code(self):
        response = vilio_exception_handler(
            exceptions.UnsupportedMediaType("application/example"),
            {},
        )
        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
        self.assertEqual(
            response.data["result"][0]["code"],
            ErrorCode.UNSUPPORTED_MEDIA_TYPE,
        )

    def test_throttled_uses_rate_limited_code(self):
        response = vilio_exception_handler(exceptions.Throttled(), {})
        self.assertEqual(response.status_code, status.HTTP_429_TOO_MANY_REQUESTS)
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.RATE_LIMITED)

    def test_unexpected_exception_returns_generic_internal_error(self):
        response = vilio_exception_handler(
            RuntimeError("database password must not appear"),
            {},
        )
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertEqual(response.data["result"][0]["code"], ErrorCode.INTERNAL_ERROR)
        self.assertNotIn("database password", str(response.data))
