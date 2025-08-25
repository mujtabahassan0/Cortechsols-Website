from rest_framework import serializers
from blogs.models import Blog, Tag
from blogs.serializers.tag_serializers import TagMinimalSerializer
from accounts.models import User
from django.conf import settings
from blogs.serializers.helper_functions import (
    validate_and_parse_images,
    validate_and_parse_tag_ids,
    validate_image_files,
    validate_and_normalize_slug,
    validate_og_image,
    generate_unique_slug,
    process_blog_images,
    process_og_image,
    cleanup_uploaded_files
)


class BlogListSerializer(serializers.ModelSerializer):
    tags = TagMinimalSerializer(many=True, read_only=True)
    author_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    author_email = serializers.CharField(source='created_by.email', read_only=True)
    images = serializers.SerializerMethodField()
    og_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Blog
        fields = [
            'id', 'title', 'slug', 'images', 'published', 
            'created_at', 'updated_at', 'tags', 'summary',
            'author_name', 'author_email', 'meta_title', 'meta_description', 
            'og_image', 'canonical_url'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at', 'author_name', 'author_email']
    
    def get_og_image(self, obj):
        if not obj.og_image:
            return ''
        
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.og_image) if obj.og_image.startswith('/') else obj.og_image
        else:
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


class BlogDetailSerializer(serializers.ModelSerializer):
    tags = TagMinimalSerializer(many=True, read_only=True)
    author_name = serializers.CharField(source='created_by.get_full_name', read_only=True)
    author_email = serializers.CharField(source='created_by.email', read_only=True)
    images = serializers.SerializerMethodField()
    og_image = serializers.SerializerMethodField()
    
    class Meta:
        model = Blog
        fields = [
            'id', 'title', 'slug', 'content', 'images', 'published',
            'created_at', 'updated_at', 'tags', 'summary',
            'author_name', 'author_email', 'meta_title', 'meta_description', 
            'og_image', 'canonical_url'
        ]
        read_only_fields = ['id', 'slug', 'created_at', 'updated_at', 'author_name', 'author_email']
    
    def get_og_image(self, obj):
        if not obj.og_image:
            return ''
        
        request = self.context.get('request')
        if request:
            return request.build_absolute_uri(obj.og_image) if obj.og_image.startswith('/') else obj.og_image
        else:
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


class BlogCreateSerializer(serializers.ModelSerializer):
    tag_ids = serializers.CharField(
        write_only=True,
        required=False,
        help_text="Comma-separated tag IDs or JSON array string"
    )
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
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    
    class Meta:
        model = Blog
        fields = ['id', 'title', 'slug', 'content', 'images', 'image_files', 'og_image_file', 'published', 'tag_ids', 'summary', 'meta_title', 'meta_description', 'og_image']
    
    def validate_title(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Blog title must be at least 5 characters long")
        return value.strip()
    
    def validate_content(self, value):
        if len(value.strip()) < 50:
            raise serializers.ValidationError("Blog content must be at least 50 characters long")
        return value.strip()
    
    def validate_images(self, value):
        return validate_and_parse_images(value)
    
    def validate_tag_ids(self, value):
        return validate_and_parse_tag_ids(value)
    
    def validate_image_files(self, value):
        return validate_image_files(value)
    
    def validate_slug(self, value):
        return validate_and_normalize_slug(value)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def create(self, validated_data):
        tag_ids = validated_data.pop('tag_ids', [])
        image_files = validated_data.pop('image_files', [])
        og_image_file = validated_data.pop('og_image_file', None)
        images = validated_data.get('images', [])
        
        if not validated_data.get('slug'):
            title = validated_data.get('title', '')
            if title:
                validated_data['slug'] = generate_unique_slug(title)
        
        validated_data['images'] = process_blog_images(images, image_files)
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file)
        
        try:
            blog = Blog.objects.create(**validated_data)
            
            if tag_ids:
                tags = Tag.objects.filter(id__in=tag_ids)
                blog.tags.add(*tags)
            
            return blog
        except Exception as e:
            cleanup_uploaded_files(validated_data.get('images', []))
            if validated_data.get('og_image'):
                cleanup_uploaded_files([validated_data['og_image']])
            raise e


class BlogUpdateSerializer(serializers.ModelSerializer):
    tag_ids = serializers.CharField(
        write_only=True,
        required=False,
        help_text="Comma-separated tag IDs or JSON array string"
    )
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
    slug = serializers.CharField(max_length=255, required=False, allow_blank=True)
    
    class Meta:
        model = Blog
        fields = ['title', 'slug', 'content', 'images', 'image_files', 'og_image_file', 'published', 'tag_ids', 'summary', 'meta_title', 'meta_description', 'og_image']
    
    def validate_title(self, value):
        if len(value.strip()) < 5:
            raise serializers.ValidationError("Blog title must be at least 5 characters long")
        return value.strip()
    
    def validate_content(self, value):
        if len(value.strip()) < 50:
            raise serializers.ValidationError("Blog content must be at least 50 characters long")
        return value.strip()
    
    def validate_images(self, value):
        return validate_and_parse_images(value)
    
    def validate_tag_ids(self, value):
        return validate_and_parse_tag_ids(value)
    
    def validate_image_files(self, value):
        return validate_image_files(value)
    
    def validate_slug(self, value):
        return validate_and_normalize_slug(value, self.instance)
    
    def validate_og_image(self, value):
        return validate_og_image(value)
    
    def update(self, instance, validated_data):
        tag_ids = validated_data.pop('tag_ids', None)
        image_files = validated_data.pop('image_files', [])
        og_image_file = validated_data.pop('og_image_file', None)
        images = validated_data.get('images', instance.images or [])
        
        validated_data['images'] = process_blog_images(images, image_files)
        validated_data['og_image'] = process_og_image(validated_data.get('og_image'), og_image_file, instance.og_image)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        instance.save()
        
        if tag_ids is not None:
            instance.tags.clear()
            if tag_ids:
                tags = Tag.objects.filter(id__in=tag_ids)
                instance.tags.add(*tags)
        
        return instance