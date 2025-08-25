from django.db import models
from accounts.models import User
from django.utils.text import slugify
from services.utils import delete_associated_images


class Service(models.Model):
    title = models.CharField(max_length=255)
    slug=models.SlugField(max_length=255, unique=True, null=True, blank=True)
    description = models.TextField()
    images = models.JSONField(default=list, blank=True, null=True, help_text="List of image URLs")
    is_active=models.BooleanField(default=True)
    created_by=models.ForeignKey(User, on_delete=models.CASCADE, related_name='services')
    created_at=models.DateTimeField(auto_now_add=True)
    updated_at=models.DateTimeField(auto_now=True)
    
    # SEO fields
    meta_title = models.CharField(max_length=255, blank=True, null=True, help_text="SEO title for search engines")
    meta_description = models.TextField(blank=True, null=True, help_text="SEO description for search engines")
    og_image = models.CharField(max_length=500, blank=True, null=True, help_text="Social sharing image URL")

    def __str__(self):
        return self.title
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    @property
    def canonical_url(self):
        from django.conf import settings
        base_url = getattr(settings, 'SITE_URL', 'https://cortechsols.com')
        return f"{base_url}/services/{self.slug}" if self.slug else None

    @property
    def main_image(self):
        return self.images[0] if self.images else None
    
    def delete(self, *args, **kwargs):
        delete_associated_images(self.images)
        super().delete(*args, **kwargs)

    class Meta:
        db_table = 'services'