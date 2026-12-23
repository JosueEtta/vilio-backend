from django.test import SimpleTestCase
from rest_framework import status

from common.error_codes import ALL_ERROR_CODES, ErrorCode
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

        self.assertEqual(
            response.data["status"]["code"],
            ErrorCode.INTERNAL_ERROR,
        )

    def test_all_error_codes_are_unique(self):
        self.assertEqual(len(ALL_ERROR_CODES), len(set(ALL_ERROR_CODES)))
