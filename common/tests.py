from django.test import SimpleTestCase
from rest_framework import exceptions, status

from common.error_codes import ALL_ERROR_CODES, ErrorCode
from common.exceptions import vilio_exception_handler
from common.response import error_response, success_response


class ApiResponseTests(SimpleTestCase):
    def test_success_response_uses_approved_envelope(self):
        response = success_response({"id": 1, "title": "Learning Python"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            {
                "status": {"success": True},
                "result": [{"id": 1, "title": "Learning Python"}],
            },
        )

    def test_success_response_keeps_list_results(self):
        response = success_response([{"id": 1}, {"id": 2}])
        self.assertEqual(response.data["result"], [{"id": 1}, {"id": 2}])

    def test_error_response_includes_custom_code(self):
        response = error_response(
            {"message": "Invalid email or password."},
            status_code=status.HTTP_401_UNAUTHORIZED,
            error_code=ErrorCode.INVALID_CREDENTIALS,
        )

        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(
            response.data,
            {
                "status": {
                    "success": False,
                    "code": ErrorCode.INVALID_CREDENTIALS,
                },
                "result": [{"message": "Invalid email or password."}],
            },
        )

    def test_error_response_defaults_to_internal_error(self):
        response = error_response({"message": "Something went wrong."})
        self.assertEqual(response.data["status"]["code"], ErrorCode.INTERNAL_ERROR)

    def test_all_error_codes_are_unique(self):
        self.assertEqual(len(ALL_ERROR_CODES), len(set(ALL_ERROR_CODES)))


class VilioExceptionHandlerTests(SimpleTestCase):
    def test_validation_error_uses_validation_code(self):
        response = vilio_exception_handler(
            exceptions.ValidationError({"email": ["Enter a valid email address."]}),
            {},
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["status"]["code"], ErrorCode.VALIDATION_ERROR)
        self.assertEqual(
            response.data["result"],
            [{"message": "Enter a valid email address.", "field": "email"}],
        )

    def test_not_found_uses_resource_not_found_code(self):
        response = vilio_exception_handler(exceptions.NotFound(), {})

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["status"]["code"], ErrorCode.RESOURCE_NOT_FOUND)

    def test_permission_denied_uses_permission_code(self):
        response = vilio_exception_handler(exceptions.PermissionDenied(), {})

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(response.data["status"]["code"], ErrorCode.PERMISSION_DENIED)

    def test_method_not_allowed_uses_method_code(self):
        response = vilio_exception_handler(
            exceptions.MethodNotAllowed("POST"),
            {},
        )

        self.assertEqual(response.status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.assertEqual(response.data["status"]["code"], ErrorCode.METHOD_NOT_ALLOWED)

    def test_unsupported_media_type_uses_media_type_code(self):
        response = vilio_exception_handler(
            exceptions.UnsupportedMediaType("application/example"),
            {},
        )

        self.assertEqual(response.status_code, status.HTTP_415_UNSUPPORTED_MEDIA_TYPE)
        self.assertEqual(
            response.data["status"]["code"],
            ErrorCode.UNSUPPORTED_MEDIA_TYPE,
        )

    def test_unexpected_exception_returns_generic_internal_error(self):
        response = vilio_exception_handler(
            RuntimeError("database password must not appear"),
            {},
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
        self.assertEqual(response.data["status"]["code"], ErrorCode.INTERNAL_ERROR)
        self.assertNotIn("database password", str(response.data))
