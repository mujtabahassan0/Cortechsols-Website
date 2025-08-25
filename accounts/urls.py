from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AdminViewSet, EditorUserViewSet

router = DefaultRouter()
router.register(r'auth', AdminViewSet, basename='admin')
router.register(r'editors', EditorUserViewSet, basename='editor')

urlpatterns = [
    path('', include(router.urls)),
]
