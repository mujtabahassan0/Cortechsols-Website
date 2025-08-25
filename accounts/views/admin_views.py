from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from ..models import User
from ..serializers.admin_serializers import AdminLoginSerializer
from ..authentication import JWTTokenManager, authenticate_admin


class AdminViewSet(viewsets.ViewSet):
    permission_classes = [AllowAny]
    
    @action(detail=False, methods=['post'], url_path='login')
    def login(self, request):
        try:
            serializer = AdminLoginSerializer(data=request.data)
            
            if serializer.is_valid():
                email = serializer.validated_data['email']
                password = serializer.validated_data['password']
                
                user = authenticate_admin(email, password)
                
                if user:
                    token = JWTTokenManager.create_token(user)
                    
                    return Response({
                        'success': True,
                        'message': 'Admin successfully logged in',
                        'token': token,
                        'expires_in': 3600,
                    }, status=status.HTTP_200_OK)
                else:
                    return Response({
                        'success': False,
                        'message': 'Invalid credentials or admin privileges required'
                    }, status=status.HTTP_401_UNAUTHORIZED)
            
            return Response({
                'success': False,
                'message': 'Invalid data',
                'errors': serializer.errors
            }, status=status.HTTP_400_BAD_REQUEST)
        except Exception as e:
            return Response({
                'success': False,
                'message': 'Login failed due to server error'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
