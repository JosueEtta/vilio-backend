from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.views import APIView

from books.models import Category
from books.permissions import IsVilioAdmin
from books.serializers import CategorySerializer
from common.error_codes import ErrorCode
from common.pagination import VilioPagination
from common.response import error_response, success_response


class CategoryListCreateView(APIView):
    """List public categories; restrict category creation to Vilio admins."""

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsVilioAdmin()]
        return [AllowAny()]

    def get(self, request):
        categories = Category.objects.all()
        search = request.query_params.get("search", "").strip()
        if search:
            categories = categories.filter(name__icontains=search)

        paginator = VilioPagination()
        page = paginator.paginate_queryset(categories, request, view=self)
        serializer = CategorySerializer(page, many=True)
        return paginator.get_paginated_response(serializer.data)

    def post(self, request):
        serializer = CategorySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                category = serializer.save()
        except IntegrityError:
            return error_response(
                "A category with this name already exists.",
                ErrorCode.DUPLICATE_RESOURCE,
                status_code=status.HTTP_409_CONFLICT,
            )

        return success_response(
            "Category created successfully.",
            CategorySerializer(category).data,
            status_code=status.HTTP_201_CREATED,
        )


class CategoryDetailView(APIView):
    """Rename or delete a category; both operations are administrator-only."""

    permission_classes = (IsVilioAdmin,)

    def patch(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id)
        serializer = CategorySerializer(
            category,
            data=request.data,
            partial=True,
        )
        serializer.is_valid(raise_exception=True)

        try:
            with transaction.atomic():
                category = serializer.save()
        except IntegrityError:
            return error_response(
                "A category with this name already exists.",
                ErrorCode.DUPLICATE_RESOURCE,
                status_code=status.HTTP_409_CONFLICT,
            )

        return success_response(
            "Category updated successfully.",
            CategorySerializer(category).data,
        )

    def delete(self, request, category_id):
        category = get_object_or_404(Category, pk=category_id)
        category.delete()
        return success_response("Category deleted successfully.")
