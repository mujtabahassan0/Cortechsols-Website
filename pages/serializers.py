from rest_framework import serializers
from .models import Page
from pages.helper_functions import (
    validate_and_normalize_slug,
    validate_og_image,
    generate_unique_slug,
    process_og_image,
    cleanup_uploaded_files
)


class PageSerializer(serializers.ModelSerializer):
    created_by_username = serializers.ReadOnlyField(source='created_by.username')
    og_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Page
        fields = [
            'id', 'title', 'slug', 'content', 'template_type', 
            'published', 'created_by', 'created_by_username', 
            'created_at', 'updated_at', 'meta_title', 'meta_description', 
            'og_image', 'canonical_url'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at', 'created_by_username']
    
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


class PageCreateSerializer(serializers.ModelSerializer):
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    og_image_file = serializers.ImageField(
        write_only=True,
        required=False,
        help_text="Open Graph image file to upload"
    )
    
    class Meta:
        model = Page
        fields = [
            'title', 'slug', 'content', 'template_type', 'published',
            'meta_title', 'meta_description', 'og_image', 'og_image_file'
        ]

    def validate_slug(self, value):
        return validate_and_normalize_slug(value)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def create(self, validated_data):
        og_image_file = validated_data.pop('og_image_file', None)
        
        if not validated_data.get('slug'):
            title = validated_data.get('title', '')
            if title:
                validated_data['slug'] = generate_unique_slug(title)
        
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file)
        
        try:
            return Page.objects.create(**validated_data)
        except Exception as e:
            if validated_data.get('og_image'):
                cleanup_uploaded_files([validated_data['og_image']])
            raise e


class PageUpdateSerializer(serializers.ModelSerializer):
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    og_image_file = serializers.ImageField(
        write_only=True,
        required=False,
        help_text="Open Graph image file to upload"
    )
    
    class Meta:
        model = Page
        fields = [
            'title', 'slug', 'content', 'template_type', 'published',
            'meta_title', 'meta_description', 'og_image', 'og_image_file'
        ]

    def validate_slug(self, value):
        return validate_and_normalize_slug(value, self.instance)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def update(self, instance, validated_data):
        og_image_file = validated_data.pop('og_image_file', None)
        
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file, instance.og_image)
        
        for field, value in validated_data.items():
            setattr(instance, field, value)
        instance.save()
        return instance