from rest_framework import viewsets, status
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.decorators import action
from django.core.exceptions import ObjectDoesNotExist
from ..models import User
from ..authentication import JWTAuthentication, JWTTokenManager
from ..serializers.editor_serializers import (
    EditorUserCreateSerializer,
    EditorUserUpdateSerializer,
    EditorUserListSerializer,
    EditorUserDetailSerializer
)


class EditorUserViewSet(viewsets.ModelViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = EditorUserUpdateSerializer
    
    def get_queryset(self):
        return User.objects.filter(is_admin=False)
    
    def get_serializer_class(self):
        if self.action == 'create':
            return EditorUserCreateSerializer
        elif self.action in ['retrieve', 'list']:
            return EditorUserListSerializer
        return EditorUserUpdateSerializer

    def check_admin_permissions(self, request):
        if not request.user.is_admin:
            raise PermissionError('Admin privileges required')

    @action(detail=False, methods=['post'], url_path='login', permission_classes=[AllowAny])
    def login(self, request):
        try:
            email = request.data.get('email')
            password = request.data.get('password')
            
            if not email or not password:
                return Response({
                    'success': False,
                    'message': 'Email and password are required'
                }, status=status.HTTP_400_BAD_REQUEST)
            
            try:
                user = User.objects.get(email=email)
            except User.DoesNotExist:
                return Response({
                    'success': False,
                    'message': 'Invalid credentials'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            if not user.check_password(password):
                return Response({
                    'success': False,
                    'message': 'Invalid credentials'
                }, status=status.HTTP_401_UNAUTHORIZED)
            
            if user.is_admin:
                return Response({
                    'success': False,
                    'message': 'Admin users should use admin login endpoint'
                }, status=status.HTTP_403_FORBIDDEN)
            
            if not user.is_active:
                return Response({
                    'success': False,
                    'message': 'Account is deactivated'
                }, status=status.HTTP_403_FORBIDDEN)
            
            token = JWTTokenManager.create_token(user)
            
            return Response({
                'success': True,
                'message': 'Editor successfully logged in',
                'token': token,
                'expires_in': 3600,
                'user': {
                    'id': user.id,
                    'email': user.email,
                    'username': user.username,
                    'is_admin': user.is_admin,
                    'is_active': user.is_active
                }
            }, status=status.HTTP_200_OK)
            
        except Exception as e:
            return Response({
                'success': False,
                'message': 'Login failed due to server error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def list(self, request, *args, **kwargs):
        try:
            self.check_admin_permissions(request)
            
            editors = self.get_queryset()
            serializer = self.get_serializer(editors, many=True)
            
            return Response({
                'success': True,
                'data': serializer.data,
                'count': editors.count()
            }, status=status.HTTP_200_OK)
            
        except PermissionError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def create(self, request, *args, **kwargs):
        try:
            self.check_admin_permissions(request)
            
            serializer = self.get_serializer(data=request.data)
            
            if serializer.is_valid():
                editor_user = serializer.save(created_by=request.user)
                
                response_serializer = EditorUserDetailSerializer(editor_user)
                
                return Response({
                    'success': True,
                    'message': 'Editor user created successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_201_CREATED)
            else:
                return Response({
                    'success': False,
                    'message': 'Invalid data',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except PermissionError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def retrieve(self, request, *args, **kwargs):
        try:
            self.check_admin_permissions(request)
            
            instance = self.get_object()
            serializer = EditorUserDetailSerializer(instance)
            
            return Response({
                'success': True,
                'data': serializer.data
            }, status=status.HTTP_200_OK)
            
        except PermissionError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def update(self, request, *args, **kwargs):
        try:
            self.check_admin_permissions(request)
            
            partial = kwargs.pop('partial', False)
            instance = self.get_object()
            serializer = self.get_serializer(instance, data=request.data, partial=partial)
            
            if serializer.is_valid():
                updated_editor = serializer.save()
                response_serializer = EditorUserDetailSerializer(updated_editor)
                
                return Response({
                    'success': True,
                    'message': 'Editor user updated successfully',
                    'data': response_serializer.data
                }, status=status.HTTP_200_OK)
            else:
                return Response({
                    'success': False,
                    'message': 'Invalid data',
                    'errors': serializer.errors
                }, status=status.HTTP_400_BAD_REQUEST)
                
        except PermissionError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    def destroy(self, request, *args, **kwargs):
        try:
            self.check_admin_permissions(request)
            
            instance = self.get_object()
            instance.delete()
            
            return Response({
                'success': True,
                'message': 'Editor user deleted successfully'
            }, status=status.HTTP_204_NO_CONTENT)
            
        except PermissionError as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_403_FORBIDDEN)
        except Exception as e:
            return Response({
                'success': False,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
