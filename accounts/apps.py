from django.apps import AppConfig
from django.db.models.signals import post_migrate
import os


def create_admin_user(sender, **kwargs):
    from .models import User
    
    try:
        admin_exists = User.objects.filter(
            username=os.environ.get('ADMIN_USERNAME', 'admin'),
            is_admin=True
        ).exists()
        
        if not admin_exists:
            admin_user = User.objects.create(
                username=os.environ.get('ADMIN_USERNAME', 'admin'),
                email=os.environ.get('ADMIN_EMAIL', 'admin@gmail.com'),
                password=os.environ.get('ADMIN_PASSWORD', 'admin001'),
                is_admin=os.environ.get('ADMIN_IS_ADMIN', 'true').lower() == 'true',
                is_active=os.environ.get('ADMIN_IS_ACTIVE', 'true').lower() == 'true',
                created_by=None
            )
            print(f"Admin user created successfully!")
        else:
            print("Admin user already exists.")
            
    except Exception as e:
        print(f"Error creating admin user: {e}")


class AccountsConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'accounts'

    def ready(self):
        post_migrate.connect(create_admin_user, sender=self)