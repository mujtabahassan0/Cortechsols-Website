import os
import uuid
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings


def validate_image_files(image_files):
    if not image_files:
        raise ValueError("No image files provided")
    
    for image_file in image_files:
        if not hasattr(image_file, 'content_type'):
            raise ValueError("Invalid file provided")
        
        if not image_file.content_type.startswith('image/'):
            raise ValueError("Only image files are allowed")
        
        if image_file.size > 5 * 1024 * 1024:
            raise ValueError("Image file size must be less than 5MB")


def upload_images(image_files, folder_name):
    uploaded_urls = []
    
    for image_file in image_files:
        file_extension = os.path.splitext(image_file.name)[1]
        filename = f"{folder_name}/{uuid.uuid4()}{file_extension}"
        
        saved_path = default_storage.save(filename, ContentFile(image_file.read()))
        image_url = f"/media/{saved_path}"
        uploaded_urls.append(image_url)
    
    return uploaded_urls


def cleanup_images(image_urls):
    for image_url in image_urls:
        try:
            if image_url.startswith('/media/'):
                relative_path = image_url[7:]
                file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                if os.path.exists(file_path):
                    os.remove(file_path)
        except:
            pass


def check_permissions(obj, user):
    if not hasattr(user, 'is_admin') or not user.is_admin:
        if obj.created_by != user:
            raise PermissionError("You can only modify your own content")


def delete_associated_images(image_urls):
    if not image_urls:
        return
    
    for image_url in image_urls:
        try:
            if image_url.startswith('/media/'):
                relative_path = image_url[7:]
                file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                
                if os.path.exists(file_path):
                    os.remove(file_path)
                
        except Exception as e:
            print(f"Error deleting image {image_url}: {str(e)}")
