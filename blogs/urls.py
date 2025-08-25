from django.urls import path, include
from rest_framework.routers import DefaultRouter
from blogs.views.tag_views import TagViewSet
from blogs.views.blog_views import BlogViewSet
from blogs.views.media_views import MediaView

router = DefaultRouter()
router.register(r'tags', TagViewSet, basename='tag')
router.register(r'blogs', BlogViewSet, basename='blog')


app_name = 'blogs'

urlpatterns = [
    path('', include(router.urls)),
    path('media/', MediaView.as_view(), name='media'),
]