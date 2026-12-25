import secrets
import uuid
from datetime import timedelta

from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.models import (
    AbstractBaseUser,
    BaseUserManager,
    PermissionsMixin,
)
from django.db import models
from django.utils import timezone


class CustomUserManager(BaseUserManager):
    """
    Manager for the email-only CustomUser model.
    """

    use_in_migrations = True

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("An email address must be provided.")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("is_active", True)

        if not extra_fields["is_staff"]:
            raise ValueError("Superuser must have is_staff=True.")
        if not extra_fields["is_superuser"]:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


class CustomUser(AbstractBaseUser, PermissionsMixin):
    """
    Custom user model with UUID primary key and email-only authentication.
    Account starts inactive until email is verified.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True)
    is_active = models.BooleanField(default=False)
    is_staff = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = CustomUserManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []

    class Meta:
        verbose_name = "user"
        verbose_name_plural = "users"

    def __str__(self) -> str:
        return self.email
    

class VerificationCode(models.Model):
    """
    Abstract base for any one-time numeric code tied to a user.
    """

    code_hash = models.CharField(max_length=128)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    last_sent_at = models.DateTimeField()
    attempts = models.PositiveSmallIntegerField(default=0)

    MAX_ATTEMPTS: int = 5
    RESEND_COOLDOWN_SECONDS: int = 60
    CODE_LIFETIME_MINUTES: int = 10

    class Meta:
        abstract = True

    def is_expired(self) -> bool:
        return timezone.now() > self.expires_at

    def can_resend(self) -> bool:
        elapsed = (timezone.now() - self.last_sent_at).total_seconds()
        return elapsed >= self.RESEND_COOLDOWN_SECONDS

    def check_code(self, raw_code: str) -> bool:
        self.attempts += 1
        self.save(update_fields=["attempts"])
        return check_password(raw_code, self.code_hash)

    @classmethod
    def create_or_rotate(cls, user: CustomUser) -> str:
        raw_code = str(secrets.randbelow(900_000) + 100_000)
        now = timezone.now()
        cls.objects.update_or_create(
            user=user,
            defaults={
                "code_hash": make_password(raw_code),
                "expires_at": now + timedelta(minutes=cls.CODE_LIFETIME_MINUTES),
                "attempts": 0,
                "last_sent_at": now,
            },
        )
        return raw_code


class EmailVerification(VerificationCode):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="email_verification",
    )

    def __str__(self) -> str:
        return f"EmailVerification for {self.user.email}"
    
    
class PasswordResetCode(VerificationCode):
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name="password_reset_code",
    )

    def __str__(self) -> str:
        return f"PasswordResetCode for {self.user.email}"
