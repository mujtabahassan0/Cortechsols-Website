from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Count
from django.shortcuts import get_object_or_404

from blogs.models import Tag
from blogs.serializers import (
    TagListSerializer,
    TagDetailSerializer,
    TagCreateSerializer,
    TagUpdateSerializer,
)


class TagViewSet(viewsets.ViewSet):
    permission_classes = [IsAuthenticated]
    
    def list(self, request):
        try:
            queryset = Tag.objects.annotate(blog_count=Count('blogs'))
            serializer = TagListSerializer(queryset, many=True)
            return Response({
                'status': 'success',
                'message': 'Tags retrieved successfully',
                'data': serializer.data,
                'count': len(serializer.data)
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to retrieve tags'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def create(self, request):
        try:
            serializer = TagCreateSerializer(data=request.data)
            if serializer.is_valid():
                tag = serializer.save()
                response_serializer = TagDetailSerializer(tag)
                return Response({
                    'status': 'success',
                    'message': 'Tag created successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_201_CREATED)
            return Response({
                'status': 'error',
                'message': 'Failed to create tag',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to create tag'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, pk=None):
        try:
            tag = get_object_or_404(Tag, pk=pk)
            serializer = TagDetailSerializer(tag)
            return Response({
                'status': 'success',
                'message': 'Tag retrieved successfully',
                'data': serializer.data
            }, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to retrieve tag'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def update(self, request, pk=None):
        try:
            tag = get_object_or_404(Tag, pk=pk)
            serializer = TagUpdateSerializer(tag, data=request.data)
            if serializer.is_valid():
                updated_tag = serializer.save()
                response_serializer = TagDetailSerializer(updated_tag)
                return Response({
                    'status': 'success',
                    'message': 'Tag updated successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'status': 'error',
                'message': 'Failed to update tag',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update tag'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def partial_update(self, request, pk=None):
        try:
            tag = get_object_or_404(Tag, pk=pk)
            serializer = TagUpdateSerializer(tag, data=request.data, partial=True)
            if serializer.is_valid():
                updated_tag = serializer.save()
                response_serializer = TagDetailSerializer(updated_tag)
                return Response({
                    'status': 'success',
                    'message': 'Tag updated successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_200_OK)
            return Response({
                'status': 'error',
                'message': 'Failed to update tag',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to update tag'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def destroy(self, request, pk=None):
        try:
            tag = get_object_or_404(Tag, pk=pk)
            tag_name = tag.name
            tag.delete()
            return Response({
                'status': 'success',
                'message': f'Tag "{tag_name}" deleted successfully'
            }, status=status.HTTP_204_NO_CONTENT)
        except Exception as e:
            return Response({
                'status': 'error',
                'message': 'Failed to delete tag'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)