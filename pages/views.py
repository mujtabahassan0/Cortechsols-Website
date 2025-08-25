from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import get_object_or_404
from .models import Page
from .serializers import PageSerializer, PageCreateSerializer, PageUpdateSerializer


class PageViewSet(viewsets.ModelViewSet):
    queryset = Page.objects.all()
    serializer_class = PageSerializer
    permission_classes = [IsAuthenticated]

    def get_serializer_class(self):
        if self.action == 'create':
            return PageCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return PageUpdateSerializer
        return PageSerializer

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        serializer = self.get_serializer(queryset, many=True)
        return Response({"message": "Pages fetched successfully", "data": serializer.data}, status=status.HTTP_200_OK)

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        page = serializer.save(created_by=request.user)
        response_serializer = PageSerializer(page)
        return Response({"message": "Page created successfully", "data": response_serializer.data}, status=status.HTTP_201_CREATED)

    def retrieve(self, request, *args, **kwargs):
        page = self.get_object()
        serializer = self.get_serializer(page)
        return Response({"message": "Page fetched successfully", "data": serializer.data}, status=status.HTTP_200_OK)

    def update(self, request, *args, **kwargs):
        page = self.get_object()
        serializer = self.get_serializer(page, data=request.data, partial=False)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        response_serializer = PageSerializer(page)
        return Response({"message": "Page updated successfully", "data": response_serializer.data}, status=status.HTTP_200_OK)

    def partial_update(self, request, *args, **kwargs):
        page = self.get_object()
        serializer = self.get_serializer(page, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        response_serializer = PageSerializer(page)
        return Response({"message": "Page updated successfully", "data": response_serializer.data}, status=status.HTTP_200_OK)

    def destroy(self, request, *args, **kwargs):
        page = self.get_object()
        page.delete()
        return Response({"message": "Page deleted successfully"}, status=status.HTTP_200_OK)
