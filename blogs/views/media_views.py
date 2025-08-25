from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from django.conf import settings

from blogs.models import Blog
from services.models import Service


class MediaView(APIView):
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        blogs_data = {}
        services_data = {}
        
        base_url = getattr(settings, 'BASE_URL', 'http://localhost:7000')
        if request:
            base_url = request.build_absolute_uri('/').rstrip('/')
        
        blogs = Blog.objects.all()
        for blog in blogs:
            if blog.images:
                full_urls = []
                for image_url in blog.images:
                    if image_url.startswith('/'):
                        full_urls.append(f"{base_url}{image_url}")
                    else:
                        full_urls.append(image_url)
                blogs_data[blog.id] = full_urls
        
        services = Service.objects.all()
        for service in services:
            if service.images:
                full_urls = []
                for image_url in service.images:
                    if image_url.startswith('/'):
                        full_urls.append(f"{base_url}{image_url}")
                    else:
                        full_urls.append(image_url)
                services_data[service.id] = full_urls
        
        return Response({
            "data": {
                "blogs": blogs_data,
                "services": services_data
            }
        }, status=status.HTTP_200_OK)
