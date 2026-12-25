from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from rest_framework import serializers
from .models import CustomUser, EmailVerification


def _is_stale(user: CustomUser) -> bool:
    if user.is_active:
        return False
    try:
        return user.email_verification.is_expired()
    except EmailVerification.DoesNotExist:
        return True


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = CustomUser
        fields = ["id", "email"]
        read_only_fields = fields


class RegisterSerializer(serializers.ModelSerializer):
    _raw_code: str = ""

    password = serializers.CharField(write_only=True)
    confirm_password = serializers.CharField(write_only=True)

    class Meta:
        model = CustomUser
        fields = ["id", "email", "password", "confirm_password"]
        extra_kwargs = {"email": {"validators": []}}

    def validate_email(self, value: str) -> str:
        value = value.lower()
        try:
            existing = CustomUser.objects.get(email__iexact=value)
        except CustomUser.DoesNotExist:
            return value

        if _is_stale(existing):
            existing.delete()
            return value

        if not existing.is_active:
            raise serializers.ValidationError(
                "This email is already being verified. "
                "Check your inbox or request a new code."
            )

        raise serializers.ValidationError("Email already registered.")

    def validate_password(self, value: str) -> str:
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value

    def validate(self, data: dict) -> dict:
        if data["password"] != data["confirm_password"]:
            raise serializers.ValidationError(
                {"confirm_password": ["Passwords must match."]}
            )
        return data

    def create(self, validated_data: dict) -> CustomUser:
        validated_data.pop("confirm_password")
        with transaction.atomic():
            user = CustomUser.objects.create_user(
                email=validated_data["email"],
                password=validated_data["password"],
                is_active=False,
            )
            self._raw_code = EmailVerification.create_or_rotate(user)
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, data: dict) -> dict:
        user = authenticate(
            request=self.context.get("request"),
            username=data["email"],
            password=data["password"],
        )

        if not user:
            raise serializers.ValidationError("Invalid credentials.")

        if not user.is_active:
            raise serializers.ValidationError(
                "Please verify your email before logging in."
            )

        data["user"] = user
        return data


class VerifyEmailSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=6)


class PasswordResetConfirmSerializer(serializers.Serializer):
    email = serializers.EmailField()
    code = serializers.CharField(max_length=6)
    password = serializers.CharField(write_only=True)

    def validate_password(self, value: str) -> str:
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages)
        return value


class ResendVerificationSerializer(serializers.Serializer):
    email = serializers.EmailField()


class DeleteAccountSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True)

    def validate_password(self, value: str) -> str:
        user = self.context["request"].user
        if not user.check_password(value):
            raise serializers.ValidationError("Incorrect password.")
        return value