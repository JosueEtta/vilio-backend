from urllib.parse import urlsplit

from rest_framework.pagination import PageNumberPagination
from rest_framework.response import Response


# Change this value to adjust both the default and maximum page size.
PAGE_SIZE = 25


class VilioPagination(PageNumberPagination):
    """Apply Vilio's standard page-number pagination response format."""

    page_size = PAGE_SIZE
    page_size_query_param = "page_size"
    max_page_size = PAGE_SIZE

    def _relative_page_link(self, link):
        if link is None:
            return None

        query = urlsplit(link).query

        # DRF omits the page parameter when the link points to page 1.
        # Keep the previous link usable by the client.
        if not query:
            return "?page=1"

        return f"?{query}"

    def get_paginated_response(self, data):
        return Response(
            {
                "status": "success",
                "result": [
                    {
                        "data": {
                            "count": self.page.paginator.count,
                            "next": self._relative_page_link(self.get_next_link()),
                            "previous": self._relative_page_link(
                                self.get_previous_link()
                            ),
                            "items": data,
                        }
                    }
                ],
            }
        )
