import json
import os
import re
import uuid
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.utils.text import slugify
from django.conf import settings
from rest_framework import serializers
from blogs.models import Blog, Tag


def validate_and_parse_images(value):

    if not value or value.strip() == '':
        return []
    
    try:
        if value.startswith('[') and value.endswith(']'):
            parsed_images = json.loads(value)
            if isinstance(parsed_images, list):
                return parsed_images
    except json.JSONDecodeError:
        pass
    
    if ',' in value:
        images = [img.strip() for img in value.split(',') if img.strip()]
    else:
        images = [value.strip()] if value.strip() else []
    
    for i, image_url in enumerate(images):
        if not isinstance(image_url, str):
            raise serializers.ValidationError(f"Image URL at index {i} must be a string")
        if len(image_url.strip()) == 0:
            raise serializers.ValidationError(f"Image URL at index {i} cannot be empty")
        if len(image_url) > 255:
            raise serializers.ValidationError(f"Image URL at index {i} is too long (max 255 characters)")
    
    return images


def validate_and_parse_tag_ids(value):

    if not value or value.strip() == '':
        return []
    
    try:
        if value.startswith('[') and value.endswith(']'):
            parsed_ids = json.loads(value)
            if isinstance(parsed_ids, list):
                tag_ids = parsed_ids
            else:
                raise serializers.ValidationError("tag_ids must be a list of integers")
        else:
            if ',' in value:
                tag_ids = [int(tid.strip()) for tid in value.split(',') if tid.strip()]
            else:
                tag_ids = [int(value.strip())] if value.strip() else []
    except (json.JSONDecodeError, ValueError):
        raise serializers.ValidationError("tag_ids must be valid integers")
    
    if tag_ids:
        existing_tags = Tag.objects.filter(id__in=tag_ids)
        if len(existing_tags) != len(tag_ids):
            raise serializers.ValidationError("One or more tag IDs are invalid")
    
    return tag_ids


def validate_image_files(value):

    if value is None:
        return []
    
    if not isinstance(value, list):
        raise serializers.ValidationError("Image files must be a list")
    
    for i, image_file in enumerate(value):
        if not hasattr(image_file, 'content_type'):
            raise serializers.ValidationError(f"Item at index {i} is not a valid file")
        
        if not image_file.content_type.startswith('image/'):
            raise serializers.ValidationError(f"File at index {i} is not an image file")
        
        if image_file.size > 5 * 1024 * 1024:
            raise serializers.ValidationError(f"Image file at index {i} is too large (max 5MB)")
    
    return value


def validate_and_normalize_slug(value, instance=None):

    if not value or value.strip() == '':
        return ''
    
    normalized_slug = re.sub(r'[^a-zA-Z0-9_-]', '-', value.lower().strip())
    normalized_slug = re.sub(r'-+', '-', normalized_slug)
    normalized_slug = normalized_slug.strip('-')
    
    if normalized_slug:
        if instance:
            if Blog.objects.filter(slug=normalized_slug).exclude(id=instance.id).exists():
                raise serializers.ValidationError("A blog with this slug already exists")
        else:
            if Blog.objects.filter(slug=normalized_slug).exists():
                raise serializers.ValidationError("A blog with this slug already exists")
    
    return normalized_slug


def validate_og_image(value):

    if not value or value.strip() == '':
        return ''
    
    if not isinstance(value, str):
        raise serializers.ValidationError("og_image must be a string URL")
    
    if len(value.strip()) == 0:
        raise serializers.ValidationError("og_image URL cannot be empty")
    
    if len(value) > 500:
        raise serializers.ValidationError("og_image URL is too long (max 500 characters)")
    
    return value.strip()


def generate_unique_slug(title):

    if not title:
        return ''
    
    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    
    while Blog.objects.filter(slug=slug).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    return slug


def upload_image_file(image_file, folder_name="blog_images"):

    file_extension = os.path.splitext(image_file.name)[1]
    filename = f"{folder_name}/{uuid.uuid4()}{file_extension}"
    
    saved_path = default_storage.save(filename, ContentFile(image_file.read()))
    return f"/media/{saved_path}"


def upload_multiple_image_files(image_files, folder_name="blog_images"):

    uploaded_urls = []
    for image_file in image_files:
        image_url = upload_image_file(image_file, folder_name)
        uploaded_urls.append(image_url)
    return uploaded_urls


def cleanup_uploaded_files(image_urls):

    for image_url in image_urls:
        try:
            if image_url.startswith('/media/'):
                relative_path = image_url[7:]
                file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                if os.path.exists(file_path):
                    os.remove(file_path)
        except Exception:
            pass


def process_blog_images(images, image_files):

    # Parse image URLs
    parsed_images = validate_and_parse_images(images) if isinstance(images, str) else (images or [])
    
    # Upload image files
    uploaded_urls = upload_multiple_image_files(image_files) if image_files else []
    
    return parsed_images + uploaded_urls


def process_og_image(og_image, og_image_file=None,  existing_og_image=None):

    if og_image_file:
        return upload_image_file(og_image_file, "blog_og_images")
    elif og_image is not None and og_image != '':
        return validate_og_image(og_image)
    else:
        return existing_og_image or ''