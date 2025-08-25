import re
import os
import uuid
from django.utils.text import slugify
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
from rest_framework import serializers
from pages.models import Page


def validate_and_normalize_slug(value, instance=None):

    if not value or value.strip() == '':
        return ''
    
    normalized_slug = re.sub(r'[^a-zA-Z0-9_-]', '-', value.lower().strip())
    normalized_slug = re.sub(r'-+', '-', normalized_slug)
    normalized_slug = normalized_slug.strip('-')
    
    if normalized_slug:
        if instance:
            if Page.objects.filter(slug=normalized_slug).exclude(id=instance.id).exists():
                raise serializers.ValidationError("A page with this slug already exists")
        else:
            if Page.objects.filter(slug=normalized_slug).exists():
                raise serializers.ValidationError("A page with this slug already exists")
    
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


def generate_unique_slug(title, instance=None):

    if not title:
        return ''
    
    base_slug = slugify(title)
    slug = base_slug
    counter = 1
    
    while Page.objects.filter(slug=slug).exclude(id=instance.id if instance else None).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1
    
    return slug


def upload_image_file(image_file, folder_name="page_images"):

    file_extension = os.path.splitext(image_file.name)[1]
    filename = f"{folder_name}/{uuid.uuid4()}{file_extension}"
    
    saved_path = default_storage.save(filename, ContentFile(image_file.read()))
    return f"/media/{saved_path}"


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


def process_og_image(og_image, og_image_file=None, existing_og_image=None):

    if og_image_file:
        return upload_image_file(og_image_file, "page_og_images")
    elif og_image is not None and og_image != '':
        return validate_og_image(og_image)
    else:
        return existing_og_image or ''
