
from rest_framework.response import Response


def api_response(success, result=None, status_code=200, code=None):
    """
    Standard response format for all Vilio API endpoints.
    """

    if result is None:
        result = []

    if not isinstance(result, list):
        result = [result]

    response_status = {
        "success": success
    }

    if not success:
        response_status["code"] = code or "INTERNAL_ERROR"

    return Response(
        {
            "status": response_status,
            "result": result
        },
        status=status_code
    )
