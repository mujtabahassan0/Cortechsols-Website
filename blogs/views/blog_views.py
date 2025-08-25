import logging
import traceback
from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticatedOrReadOnly, AllowAny
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q
import os
import uuid
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings

# Set up logger
logger = logging.getLogger(__name__)

from blogs.models import Blog
from blogs.serializers import (
    BlogListSerializer,
    BlogDetailSerializer,
    BlogCreateSerializer,
    BlogUpdateSerializer,
)


class BlogViewSet(viewsets.ModelViewSet):

    queryset = Blog.objects.all()
    permission_classes = [IsAuthenticatedOrReadOnly]
    
    def get_permissions(self):

        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return super().get_permissions()
    
    def get_serializer_class(self):

        if self.action == 'list':
            return BlogListSerializer
        elif self.action == 'retrieve':
            return BlogDetailSerializer
        elif self.action == 'create':
            return BlogCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return BlogUpdateSerializer
        else:
            return BlogListSerializer
    
    def get_queryset(self):

        queryset = Blog.objects.select_related('created_by').prefetch_related('tags')
        
        return queryset
    
    def list(self, request, *args, **kwargs):
        try:
            queryset = self.get_queryset()
            serializer = self.get_serializer(queryset, many=True)
            return Response({"message": "Blogs fetched successfully", "data": serializer.data}, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error in blog list: {str(e)}")
            return Response({"error": "Failed to fetch blogs"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            return Response({"message": "Blog fetched successfully", "data": serializer.data}, status=status.HTTP_200_OK)
        except Blog.DoesNotExist:
            return Response({"error": "Blog not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            logger.error(f"Error in blog retrieve: {str(e)}")
            return Response({"error": "Failed to fetch blog"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def create(self, request, *args, **kwargs):
        try:
            if not request.user.is_authenticated:
                return Response({"error": "Authentication required"}, status=status.HTTP_401_UNAUTHORIZED)
            
            serializer = self.get_serializer(data=request.data)
            
            if not serializer.is_valid():
                return Response({"error": "Validation failed", "details": serializer.errors}, status=status.HTTP_400_BAD_REQUEST)
            
            blog = serializer.save(created_by=request.user)
            return Response({"message": "Blog created successfully", "data": serializer.data}, status=status.HTTP_201_CREATED)
            
        except Exception as e:
            return Response({
                "error": "Failed to create blog",
                "details": str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def update(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            
            if not request.user.is_admin and instance.created_by != request.user:
                return Response(
                    {"error": "You can only edit your own blogs"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            serializer = self.get_serializer(instance, data=request.data, partial=False)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({"message": "Blog updated successfully", "data": serializer.data}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": "Failed to update blog"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def partial_update(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            
            if not request.user.is_admin and instance.created_by != request.user:
                return Response(
                    {"error": "You can only edit your own blogs"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            serializer = self.get_serializer(instance, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            serializer.save()
            return Response({"message": "Blog updated successfully", "data": serializer.data}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": "Failed to update blog"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def destroy(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            
            if not request.user.is_admin and instance.created_by != request.user:
                return Response(
                    {"error": "You can only delete your own blogs"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            instance.delete()
            return Response({"message": "Blog deleted successfully"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": "Failed to delete blog"}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'], url_path='add-images')
    def add_images(self, request, pk=None):

        try:
            blog = self.get_object()
            
            if not request.user.is_admin and blog.created_by != request.user:
                return Response(
                    {"error": "You can only add images to your own blogs"}, 
                    status=status.HTTP_403_FORBIDDEN
                )
            
            image_files = request.FILES.getlist('image_files')
            
            if not image_files:
                return Response(
                    {"error": "No image files provided"}, 
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            for image_file in image_files:
                if not hasattr(image_file, 'content_type'):
                    return Response(
                        {"error": "Invalid file provided"}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if not image_file.content_type.startswith('image/'):
                    return Response(
                        {"error": "Only image files are allowed"}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
                
                if image_file.size > 5 * 1024 * 1024:
                    return Response(
                        {"error": "Image file size must be less than 5MB"}, 
                        status=status.HTTP_400_BAD_REQUEST
                    )
            
            uploaded_image_urls = []
            for image_file in image_files:
                file_extension = os.path.splitext(image_file.name)[1]
                filename = f"blog_images/{uuid.uuid4()}{file_extension}"
                
                saved_path = default_storage.save(filename, ContentFile(image_file.read()))
                image_url = f"/media/{saved_path}"
                uploaded_image_urls.append(image_url)
            
            current_images = blog.images or []
            updated_images = current_images + uploaded_image_urls
            blog.images = updated_images
            blog.save()
            
            serializer = BlogDetailSerializer(blog, context={'request': request})
            return Response({
                "message": f"{len(uploaded_image_urls)} images added successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            for image_url in uploaded_image_urls:
                try:
                    if image_url.startswith('/media/'):
                        relative_path = image_url[7:]
                        file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                        if os.path.exists(file_path):
                            os.remove(file_path)
                except:
                    pass
            
            return Response(
                {"error": f"Failed to add images: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
