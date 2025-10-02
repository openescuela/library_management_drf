from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Author, Book, Profile, Loan
from rest_framework.validators import UniqueValidator

class AuthorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Author
        fields = ["id","first_name","last_name","date_of_birth","nationality"]

class BookSerializer(serializers.ModelSerializer):
    author = AuthorSerializer(read_only=True)
    author_id = serializers.PrimaryKeyRelatedField(queryset=Author.objects.all(), source="author", write_only=True)

    class Meta:
        model = Book
        fields = ["id","title","author","author_id","publication_date","ISBN","available_copies","total_copies"]

from rest_framework import serializers
from .models import Profile

class ProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = Profile
        fields = ["address", "phone", "avatar"]

    def to_representation(self, instance):
        """
        Safely serialize the Profile instance.
        If instance is None, return default empty values.
        This prevents 500 errors if the profile is not yet created.
        """
        if instance is None:
            return {
                "address": "",
                "phone": "",
                "avatar": "profile_pics/default-profile.png"
            }
        return super().to_representation(instance)


class UserSerializer(serializers.ModelSerializer):
    profile = ProfileSerializer(read_only=True)
    email = serializers.EmailField(required=True, validators=[UniqueValidator(queryset=User.objects.all())])

    class Meta:
        model = User
        fields = ["id","username","email","first_name","last_name","password","profile","is_staff"]
        extra_kwargs = {"password": {"write_only": True, "min_length": 6}}

    def create(self, validated_data):
        profile_data = validated_data.pop("profile", {})
        password = validated_data.pop("password")
        user = User(**validated_data)
        user.set_password(password)
        user.save()

        # Create profile safely
        defaults = {
            "address": profile_data.get("address", ""),
            "phone": profile_data.get("phone", ""),
            "avatar": profile_data.get("avatar", None),
        }
        Profile.objects.update_or_create(user=user, defaults=defaults)

        return user

    def update(self, instance, validated_data):
        profile_data = validated_data.pop("profile", {})
        password = validated_data.pop("password", None)
        for attr, val in validated_data.items():
            setattr(instance, attr, val)
        if password:
            instance.set_password(password)
        instance.save()
        if profile_data:
            Profile.objects.update_or_create(user=instance, defaults=profile_data)
        return instance

class LoanSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    user_id = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), write_only=True, source="user")
    book = BookSerializer(read_only=True)
    book_id = serializers.PrimaryKeyRelatedField(queryset=Book.objects.all(), write_only=True, source="book")

    class Meta:
        model = Loan
        fields = ["id","user","user_id","book","book_id","borrow_date","return_date","status"]

    def validate(self, attrs):
        # when creating new loan ensure availability
        if self.instance is None:
            book = attrs.get("book")
            if book.available_copies < 1:
                raise serializers.ValidationError("No available copies to borrow.")
        return attrs

    def create(self, validated_data):
        # decrement available copies atomically
        book = validated_data["book"]
        if book.available_copies < 1:
            raise serializers.ValidationError("No available copies.")
        book.available_copies = max(0, book.available_copies - 1)
        book.save()
        loan = Loan.objects.create(**validated_data)
        return loan

    def update(self, instance, validated_data):
        # Use for marking returned externally if needed.
        status = validated_data.get("status", instance.status)
        if instance.status == "ongoing" and status == "returned":
            # increment book copies
            book = instance.book
            book.available_copies = min(book.total_copies, book.available_copies + 1)
            book.save()
            instance.return_date = validated_data.get("return_date", instance.return_date)
            instance.status = "returned"
            instance.save()
        else:
            # other updates
            for k,v in validated_data.items():
                setattr(instance, k, v)
            instance.save()
        return instance
