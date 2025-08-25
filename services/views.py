from rest_framework import viewsets, status
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from rest_framework.decorators import action
from django.db.models import Q

from services.models import Service
from services.serializers import (
    ServiceListSerializer,
    ServiceDetailSerializer,
    ServiceCreateSerializer,
    ServiceUpdateSerializer,
)
from services.utils import (
    validate_image_files,
    upload_images,
    cleanup_images,
    check_permissions,
)


class ServiceViewSet(viewsets.ModelViewSet):
    queryset = Service.objects.all()
    permission_classes = [IsAuthenticated]
    
    def get_permissions(self):
        """
        Override permissions to allow public access to list and retrieve actions
        """
        if self.action in ['list', 'retrieve']:
            return [AllowAny()]
        return super().get_permissions()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return ServiceListSerializer
        elif self.action == 'retrieve':
            return ServiceDetailSerializer
        elif self.action == 'create':
            return ServiceCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ServiceUpdateSerializer
        else:
            return ServiceListSerializer
    
    def get_queryset(self):
        queryset = Service.objects.select_related('created_by')
        
        return queryset
    
    def create(self, request, *args, **kwargs):
        try:
            serializer = self.get_serializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            service = serializer.save(created_by=request.user)
            
            detail_serializer = ServiceDetailSerializer(service)
            return Response({
                "message": "Service created successfully",
                "data": detail_serializer.data
            }, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response({
                "error": "Failed to create service"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def list(self, request, *args, **kwargs):
        try:
            queryset = self.filter_queryset(self.get_queryset())
            serializer = self.get_serializer(queryset, many=True)
            return Response({
                "message": "Services fetched successfully",
                "data": serializer.data
            })
        except Exception as e:
            return Response({
                "error": "Failed to fetch services"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def retrieve(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            serializer = self.get_serializer(instance)
            return Response({
                "message": "Service fetched successfully",
                "data": serializer.data
            })
        except Service.DoesNotExist:
            return Response({"error": "Service not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as e:
            return Response({
                "error": "Failed to fetch service"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def update(self, request, *args, **kwargs):
        try:
            partial = kwargs.pop('partial', False)
            instance = self.get_object()
            
            if not hasattr(request.user, 'is_admin') or not request.user.is_admin:
                if instance.created_by != request.user:
                    return Response(
                        {"detail": "You can only edit your own services"}, 
                        status=status.HTTP_403_FORBIDDEN
                    )
            
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            serializer.is_valid(raise_exception=True)
            service = serializer.save()
            
            detail_serializer = ServiceDetailSerializer(service)
            return Response({
                "message": "Service updated successfully",
                "data": detail_serializer.data
            })
        except Exception as e:
            return Response({
                "error": "Failed to update service"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def partial_update(self, request, *args, **kwargs):
        try:
            kwargs['partial'] = True
            return self.update(request, *args, **kwargs)
        except Exception as e:
            return Response({
                "error": "Failed to update service"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    def destroy(self, request, *args, **kwargs):
        try:
            instance = self.get_object()
            
            if not hasattr(request.user, 'is_admin') or not request.user.is_admin:
                if instance.created_by != request.user:
                    return Response(
                        {"detail": "You can only delete your own services"}, 
                        status=status.HTTP_403_FORBIDDEN
                    )
            
            instance.delete()
            return Response({"message": "Service deleted successfully"}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({
                "error": "Failed to delete service"
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
    
    @action(detail=True, methods=['post'], url_path='add-images')
    def add_images(self, request, pk=None):
        uploaded_urls = []
        
        try:
            service = self.get_object()
            check_permissions(service, request.user)
            
            image_files = request.FILES.getlist('image_files')
            validate_image_files(image_files)
            
            uploaded_urls = upload_images(image_files, 'service_images')
            
            current_images = service.images or []
            service.images = current_images + uploaded_urls
            service.save()
            
            serializer = ServiceDetailSerializer(service, context={'request': request})
            return Response({
                "message": f"{len(uploaded_urls)} images added successfully",
                "data": serializer.data
            }, status=status.HTTP_200_OK)
            
        except (ValueError, PermissionError) as e:
            cleanup_images(uploaded_urls)
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            cleanup_images(uploaded_urls)
            return Response(
                {"error": f"Failed to add images: {str(e)}"}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )