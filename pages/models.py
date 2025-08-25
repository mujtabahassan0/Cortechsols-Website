from django.db import models
from accounts.models import User


class Page(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    content = models.TextField()
    template_type = models.CharField(max_length=100)
    published = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_pages')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # SEO fields
    meta_title = models.CharField(max_length=255, blank=True, null=True, help_text="SEO title for search engines")
    meta_description = models.TextField(blank=True, null=True, help_text="SEO description for search engines")
    og_image = models.CharField(max_length=500, blank=True, null=True, help_text="Social sharing image URL")

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title

    @property
    def canonical_url(self):
        from django.conf import settings
        base_url = getattr(settings, 'SITE_URL', 'https://cortechsols.com')
        return f"{base_url}/pages/{self.slug}" if self.slug else None

