import logging
from django.conf import settings
from django.core.mail import send_mail

logger = logging.getLogger(__name__)


def _send(subject: str, message: str, recipient: str) -> None:
    """
    Low-level send wrapper.
    """
    try:
        send_mail(
            subject=subject,
            message=message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[recipient],
            fail_silently=False,
        )
    except Exception as exc:
        logger.error(
            "Failed to send email to %s - subject: %r - error: %s",
            recipient,
            subject,
            exc,
        )
        raise RuntimeError("Email delivery failed.") from exc


def send_verification_email(recipient: str, raw_code: str, lifetime_minutes: int) -> None:
    _send(
        subject="Verify your email address",
        message=(
            f"Your verification code is: {raw_code}\n\n"
            f"This code expires in {lifetime_minutes} minutes.\n\n"
            "If you did not create an account, you can safely ignore this email."
        ),
        recipient=recipient,
    )


def send_password_reset_email(recipient: str, raw_code: str, lifetime_minutes: int) -> None:
    _send(
        subject="Reset your password",
        message=(
            f"Your password reset code is: {raw_code}\n\n"
            f"This code expires in {lifetime_minutes} minutes.\n\n"
            "If you did not request a password reset, you can safely ignore this email."
        ),
        recipient=recipient,
    )