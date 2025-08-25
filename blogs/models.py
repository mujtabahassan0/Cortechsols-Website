import os
from accounts.models import User
from django.conf import settings
from django.db import models
from django.utils.text import slugify


class Tag(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True)
    
    def __str__(self):
        return self.name
    
    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)
    
    class Meta:
        db_table = 'tags'


class Blog(models.Model):
    title = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True, null=True, blank=True)
    content = models.TextField()
    images = models.JSONField(default=list, blank=True, null=True, help_text="List of image URLs")
    summary = models.TextField(blank=True, null=True)
    published = models.BooleanField(default=False)
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='blogs')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    tags = models.ManyToManyField(Tag, through='BlogTag', related_name='blogs')
    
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
        base_url = getattr(settings, 'SITE_URL', 'https://cortechsols.com')
        return f"{base_url}/blog/{self.slug}" if self.slug else None
    
    @property
    def main_image(self):
        return self.images[0] if self.images else None
    
    def delete_associated_images(self):
        if not self.images:
            return
        
        for image_url in self.images:
            try:
                if image_url.startswith('/media/'):
                    relative_path = image_url[7:]
                    file_path = os.path.join(settings.MEDIA_ROOT, relative_path)
                    if os.path.exists(file_path):
                        os.remove(file_path)
                    else:
                        pass
                else:
                    pass
            except Exception as e:
                pass
    
    def delete(self, *args, **kwargs):
        self.delete_associated_images()
        
        super().delete(*args, **kwargs)
    
    class Meta:
        db_table = 'blogs'
        ordering = ['-created_at']


class BlogTag(models.Model):
    blog = models.ForeignKey(Blog, on_delete=models.CASCADE)
    tag = models.ForeignKey(Tag, on_delete=models.CASCADE)
    
    class Meta:
        db_table = 'blog_tags'
        unique_together = ['blog', 'tag']