from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from institutions.models import Institution
from .models import Membership

User = get_user_model()


class InstitutionRegistrationSerializer(serializers.Serializer):
    institution_name = serializers.CharField(max_length=200)
    institution_slug = serializers.SlugField(max_length=80)
    institution_type = serializers.ChoiceField(choices=Institution.InstitutionType.choices)
    admin_name = serializers.CharField(max_length=150)
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=10, trim_whitespace=False)

    def validate_email(self, value):
        value = User.objects.normalize_email(value).lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate_institution_slug(self, value):
        if Institution.objects.filter(slug__iexact=value).exists():
            raise serializers.ValidationError("This institution URL identifier is already in use.")
        return value.lower()

    def validate(self, attrs):
        try:
            validate_password(attrs["password"], user=User(email=attrs.get("email", "")))
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        return attrs

    @transaction.atomic
    def create(self, validated_data):
        institution = Institution.objects.create(
            name=validated_data["institution_name"],
            slug=validated_data["institution_slug"],
            institution_type=validated_data["institution_type"],
        )
        parts = validated_data["admin_name"].strip().split(maxsplit=1)
        user = User.objects.create_user(
            email=validated_data["email"],
            password=validated_data["password"],
            first_name=parts[0],
            last_name=parts[1] if len(parts) > 1 else "",
        )
        Membership.objects.create(user=user, institution=institution, role=Membership.Role.INSTITUTION_ADMIN)
        return user


class MembershipSerializer(serializers.ModelSerializer):
    institution_name = serializers.CharField(source="institution.name", read_only=True)
    institution_slug = serializers.CharField(source="institution.slug", read_only=True)
    institution_type = serializers.CharField(source="institution.institution_type", read_only=True)

    class Meta:
        model = Membership
        fields = ("id", "institution", "institution_name", "institution_slug", "institution_type", "role", "is_active")


class CurrentUserSerializer(serializers.ModelSerializer):
    memberships = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "email", "first_name", "last_name", "is_staff", "memberships")

    def get_memberships(self, obj):
        active = obj.memberships.filter(is_active=True, institution__is_active=True).select_related("institution")
        return MembershipSerializer(active, many=True).data
