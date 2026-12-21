from rest_framework.response import Response


def api_response(success, result=None, status_code=200):
    """
    Standard response format for all Vilio API endpoints.
    """

    if result is None:
        result = []

    if not isinstance(result, list):
        result = [result]

    return Response(
        {
            "status": {
                "success": success
            },
            "result": result
        },
        status=status_code
    )