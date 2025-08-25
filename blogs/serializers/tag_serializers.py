from rest_framework import serializers
from blogs.models import Tag


class TagListSerializer(serializers.ModelSerializer):

    blog_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'blog_count']
        read_only_fields = ['id', 'slug', 'blog_count']
    
    def get_blog_count(self, obj):
        """Get the number of blogs associated with this tag"""
        return obj.blogs.count()


class TagDetailSerializer(serializers.ModelSerializer):

    blog_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'slug', 'blog_count']
        read_only_fields = ['id', 'slug', 'blog_count']
    
    def get_blog_count(self, obj):
        """Get the number of blogs associated with this tag"""
        return obj.blogs.count()


class TagCreateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag
        fields = ['name']
    
    def validate_name(self, value):
        """Validate tag name"""
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Tag name must be at least 2 characters long")
        return value.strip()
    
    def create(self, validated_data):
        """Create a new tag with auto-generated slug"""
        return Tag.objects.create(**validated_data)


class TagUpdateSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag
        fields = ['name']
    
    def validate_name(self, value):
        """Validate tag name"""
        if len(value.strip()) < 2:
            raise serializers.ValidationError("Tag name must be at least 2 characters long")
        return value.strip()
    
    def update(self, instance, validated_data):
        """Update tag and regenerate slug if name changes"""
        instance.name = validated_data.get('name', instance.name)
        instance.save()
        return instance


class TagMinimalSerializer(serializers.ModelSerializer):

    class Meta:
        model = Tag
        fields = ['id', 'name']
