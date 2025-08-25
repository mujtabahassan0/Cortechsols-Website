from rest_framework import serializers
from services.models import Service
from django.conf import settings
from services.helper_functions import (
    validate_and_parse_images,
    validate_image_files,
    validate_and_normalize_slug,
    validate_og_image,
    generate_unique_slug,
    process_service_images,
    process_og_image,
    cleanup_uploaded_files
)


class ServiceListSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='created_by.username', read_only=True)
    author_email = serializers.CharField(source='created_by.email', read_only=True)
    images = serializers.SerializerMethodField()
    og_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Service
        fields = [
            'id', 'title', 'slug', 'description', 'images', 'is_active',
            'created_at', 'updated_at', 'author_name', 'author_email',
            'meta_title', 'meta_description', 'og_image', 'canonical_url'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at', 'author_name', 'author_email']
    
    def get_og_image(self, obj):
        if not obj.og_image:
            return ''
        
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.og_image) if obj.og_image.startswith('/') else obj.og_image
        else:
            from django.conf import settings
            base_url = getattr(settings, 'SITE_URL', 'https://cortechsols.com')
            return f"{base_url}{obj.og_image}" if obj.og_image.startswith('/') else obj.og_image
    
    def get_images(self, obj):
        if not obj.images:
            return []
        
        request = self.context.get('request')
        if request:
            return [request.build_absolute_uri(image_url) if image_url.startswith('/') else image_url for image_url in obj.images]
        else:
            base_url = getattr(settings, 'BASE_URL', 'http://localhost:7000')
            return [f"{base_url}{image_url}" if image_url.startswith('/') else image_url for image_url in obj.images]


class ServiceDetailSerializer(serializers.ModelSerializer):
    author_name = serializers.CharField(source='created_by.username', read_only=True)
    author_email = serializers.CharField(source='created_by.email', read_only=True)
    images = serializers.SerializerMethodField()
    og_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Service
        fields = [
            'id', 'title', 'slug', 'description', 'images', 'is_active',
            'created_at', 'updated_at', 'author_name', 'author_email',
            'meta_title', 'meta_description', 'og_image', 'canonical_url'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at', 'author_name', 'author_email']
    
    def get_og_image(self, obj):
        if not obj.og_image:
            return ''
        
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.og_image) if obj.og_image.startswith('/') else obj.og_image
        else:
            from django.conf import settings
            base_url = getattr(settings, 'SITE_URL', 'https://cortechsols.com')
            return f"{base_url}{obj.og_image}" if obj.og_image.startswith('/') else obj.og_image
    
    def get_images(self, obj):
        if not obj.images:
            return []
        
        request = self.context.get('request')
        if request:
            return [request.build_absolute_uri(image_url) if image_url.startswith('/') else image_url for image_url in obj.images]
        else:
            base_url = getattr(settings, 'BASE_URL', 'http://localhost:7000')
            return [f"{base_url}{image_url}" if image_url.startswith('/') else image_url for image_url in obj.images]


class ServiceCreateSerializer(serializers.ModelSerializer):
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    images = serializers.CharField(
        required=False,
        help_text="Comma-separated image URLs or JSON array string"
    )
    image_files = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False,
        help_text="List of image files to upload"
    )
    og_image_file = serializers.ImageField(
        write_only=True,
        required=False,
        help_text="Open Graph image file to upload"
    )
    
    class Meta:
        model = Service
        fields = ['title', 'slug', 'description', 'images', 'image_files', 'og_image_file', 'is_active', 'meta_title', 'meta_description', 'og_image']
    
    def validate_title(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Service title must be at least 3 characters long")
        return value.strip()
    
    def validate_description(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Service description must be at least 10 characters long")
        return value.strip()
    
    def validate_images(self, value):
        return validate_and_parse_images(value)
    
    def validate_image_files(self, value):
        return validate_image_files(value)
    
    def validate_slug(self, value):
        return validate_and_normalize_slug(value)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def create(self, validated_data):
        image_files = validated_data.pop('image_files', [])
        og_image_file = validated_data.pop('og_image_file', None)
        images = validated_data.get('images', [])
        
        if not validated_data.get('slug'):
            title = validated_data.get('title', '')
            if title:
                validated_data['slug'] = generate_unique_slug(title)
        
        validated_data['images'] = process_service_images(images, image_files)
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file)
        
        try:
            service = Service.objects.create(**validated_data)
            return service
        except Exception as e:
            cleanup_uploaded_files(validated_data.get('images', []))
            if validated_data.get('og_image'):
                cleanup_uploaded_files([validated_data['og_image']])
            raise e


class ServiceUpdateSerializer(serializers.ModelSerializer):
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    images = serializers.CharField(
        required=False,
        help_text="Comma-separated image URLs or JSON array string"
    )
    image_files = serializers.ListField(
        child=serializers.ImageField(),
        write_only=True,
        required=False,
        help_text="List of image files to upload"
    )
    og_image_file = serializers.ImageField(
        write_only=True,
        required=False,
        help_text="Open Graph image file to upload"
    )
    
    class Meta:
        model = Service
        fields = ['title', 'slug', 'description', 'images', 'image_files', 'og_image_file', 'is_active', 'meta_title', 'meta_description', 'og_image']
    
    def validate_title(self, value):
        if len(value.strip()) < 3:
            raise serializers.ValidationError("Service title must be at least 3 characters long")
        return value.strip()
    
    def validate_description(self, value):
        if len(value.strip()) < 10:
            raise serializers.ValidationError("Service description must be at least 10 characters long")
        return value.strip()
    
    def validate_images(self, value):
        return validate_and_parse_images(value)
    
    def validate_image_files(self, value):
        return validate_image_files(value)
    
    def validate_slug(self, value):
        return validate_and_normalize_slug(value, self.instance)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def update(self, instance, validated_data):
        image_files = validated_data.pop('image_files', [])
        og_image_file = validated_data.pop('og_image_file', None)
        images = validated_data.get('images', instance.images or [])
        
        validated_data['images'] = process_service_images(images, image_files)
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file, instance.og_image)
        
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance