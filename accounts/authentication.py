import jwt
from datetime import datetime, timedelta
from django.conf import settings
from rest_framework import authentication
from rest_framework.exceptions import AuthenticationFailed
from .models import User


class JWTAuthentication(authentication.BaseAuthentication):
    
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None
        
        try:
            token = auth_header.split(' ')[1]
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            
            exp_timestamp = payload.get('exp')
            if exp_timestamp and datetime.fromtimestamp(exp_timestamp) < datetime.now():
                raise AuthenticationFailed('Token has expired')
            
            user_id = payload.get('user_id')
            if not user_id:
                raise AuthenticationFailed('Invalid token')
            
            user = User.objects.get(id=user_id)
            if not user.is_active:
                raise AuthenticationFailed('User is inactive')
            return (user, token)
            
        except jwt.InvalidTokenError:
            raise AuthenticationFailed('Invalid token')
        except User.DoesNotExist:
            raise AuthenticationFailed('User not found')
        except IndexError:
            raise AuthenticationFailed('Invalid authorization header')


class JWTTokenManager:
    
    @staticmethod
    def create_token(user):
        if not user.is_active:
            raise ValueError('User is inactive')
        
        payload = {
            'user_id': user.id,
            'email': user.email,
            'username': user.username,
            'is_admin': user.is_admin,
            'exp': datetime.utcnow() + timedelta(hours=1),
            'iat': datetime.utcnow()
        }
        
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm='HS256')
        return token
    
    @staticmethod
    def validate_token(token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            
            exp_timestamp = payload.get('exp')
            if exp_timestamp and datetime.fromtimestamp(exp_timestamp) < datetime.now():
                raise ValueError('Token has expired')
            
            user_id = payload.get('user_id')
            if not user_id:
                raise ValueError('Invalid token payload')
            
            user = User.objects.get(id=user_id)
            if not user.is_active:
                raise ValueError('User is inactive')
            
    
            
            return user
            
        except jwt.InvalidTokenError:
            raise ValueError('Invalid token')
        except User.DoesNotExist:
            raise ValueError('User not found')
    
    @staticmethod
    def get_token_payload(token):
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=['HS256'])
            return payload
        except jwt.InvalidTokenError:
            raise ValueError('Invalid token')


def authenticate_admin(email, password):
    try:
        user = User.objects.get(email=email)
        
        if not user.check_password(password):
            return None
        
        if not user.is_admin:
            return None
        
        if not user.is_active:
            return None
        
        return user
        
    except User.DoesNotExist:
        return None
