import logging

from django.contrib.auth import get_user_model, login, logout, update_session_auth_hash
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .emails import send_verification_email, send_password_reset_email
from .models import EmailVerification, PasswordResetCode
from .serializers import (
    DeleteAccountSerializer,
    LoginSerializer,
    PasswordResetConfirmSerializer,
    RegisterSerializer,
    ResendVerificationSerializer,
    UserSerializer,
    VerifyEmailSerializer,
)

logger = logging.getLogger(__name__)

User = get_user_model()


# ---------------------------------------------------------------------------
# Auth views
# ---------------------------------------------------------------------------


@method_decorator(ensure_csrf_cookie, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        try:
            send_verification_email(
                recipient=user.email,
                raw_code=serializer._raw_code,
                lifetime_minutes=EmailVerification.CODE_LIFETIME_MINUTES,
            )
        except RuntimeError:
            logger.warning("Verification email failed on registration for: %s", user.email)
            return Response(
                {
                    "message": (
                        "Account created but we could not send the verification email. "
                        "Please use 'resend verification' to get your code."
                    )
                },
                status=status.HTTP_201_CREATED,
            )

        logger.info("New account registered: %s", user.email)
        return Response(
            {"message": "Account created. Please check your email for a verification code."},
            status=status.HTTP_201_CREATED,
        )


@method_decorator(ensure_csrf_cookie, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        login(request, user)
        logger.info("User logged in: %s", user.email)
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        logger.info("User logged out: %s", request.user.email)
        logout(request)
        return Response({"message": "Logged out successfully."}, status=status.HTTP_200_OK)


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(UserSerializer(request.user).data, status=status.HTTP_200_OK)


# ---------------------------------------------------------------------------
# Email verification
# ---------------------------------------------------------------------------


class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "verify_email"

    def post(self, request):
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"]
        code = serializer.validated_data["code"]

        try:
            user = User.objects.get(email=email)
            verification = EmailVerification.objects.get(user=user)
        except (User.DoesNotExist, EmailVerification.DoesNotExist):
            logger.warning("Verify attempt for unknown email: %s", email)
            return Response(
                {"error": "Invalid email or verification code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if verification.is_expired():
            verification.delete()
            logger.warning("Expired verification code used for: %s", email)
            return Response(
                {"error": "Verification code expired. Please request a new one."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if verification.attempts >= EmailVerification.MAX_ATTEMPTS:
            verification.delete()
            logger.warning(
                "Verification max attempts exceeded for: %s - record deleted", email
            )
            return Response(
                {"error": "Too many failed attempts. Please request a new code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not verification.check_code(code):
            remaining = EmailVerification.MAX_ATTEMPTS - verification.attempts
            logger.warning(
                "Invalid verification code for: %s - %d attempt(s) remaining",
                email,
                remaining,
            )
            return Response(
                {"error": f"Invalid code. {remaining} attempt(s) remaining."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.is_active = True
        user.save(update_fields=["is_active"])
        verification.delete()

        login(request, user)

        logger.info("Email verified and session created for: %s", user.email)
        return Response(UserSerializer(user).data, status=status.HTTP_200_OK)


class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "resend_verification"

    def post(self, request):
        serializer = ResendVerificationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].lower()

        generic_response = Response(
            {"message": "If the account exists and is unverified, a new code has been sent."},
            status=status.HTTP_200_OK,
        )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return generic_response

        if user.is_active:
            return generic_response

        try:
            verification = EmailVerification.objects.get(user=user)
        except EmailVerification.DoesNotExist:
            verification = None

        if verification and not verification.can_resend():
            return Response(
                {"error": "Please wait before requesting another code."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        raw_code = EmailVerification.create_or_rotate(user)

        try:
            send_verification_email(
                recipient=user.email,
                raw_code=raw_code,
                lifetime_minutes=EmailVerification.CODE_LIFETIME_MINUTES,
            )
        except RuntimeError:
            return Response(
                {"error": "Could not send email. Please try again shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        logger.info("Verification code resent to: %s", email)
        return generic_response


# ---------------------------------------------------------------------------
# Password reset
# ---------------------------------------------------------------------------


class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        email = request.data.get("email", "").strip().lower()

        generic_response = Response(
            {"message": "If that email is registered, a reset code has been sent."},
            status=status.HTTP_200_OK,
        )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return generic_response

        if not user.is_active:
            return generic_response

        raw_code = PasswordResetCode.create_or_rotate(user)

        try:
            send_password_reset_email(
                recipient=user.email,
                raw_code=raw_code,
                lifetime_minutes=PasswordResetCode.CODE_LIFETIME_MINUTES,
            )
        except RuntimeError:
            return Response(
                {"error": "Could not send email. Please try again shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        logger.info("Password reset code sent to: %s", email)
        return generic_response


class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_confirm"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        email = serializer.validated_data["email"].lower()
        code = serializer.validated_data["code"]
        new_password = serializer.validated_data["password"]

        try:
            user = User.objects.get(email=email)
            reset = PasswordResetCode.objects.get(user=user)
        except (User.DoesNotExist, PasswordResetCode.DoesNotExist):
            logger.warning("Reset confirm attempt for unknown email: %s", email)
            return Response(
                {"error": "Invalid email or reset code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if reset.is_expired():
            reset.delete()
            logger.warning("Expired reset code used for: %s", email)
            return Response(
                {"error": "Reset code expired. Please request a new one."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if reset.attempts >= PasswordResetCode.MAX_ATTEMPTS:
            reset.delete()
            logger.warning(
                "Password reset max attempts exceeded for: %s - record deleted", email
            )
            return Response(
                {"error": "Too many failed attempts. Please request a new code."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not reset.check_code(code):
            remaining = PasswordResetCode.MAX_ATTEMPTS - reset.attempts
            logger.warning(
                "Invalid reset code for: %s - %d attempt(s) remaining",
                email,
                remaining,
            )
            return Response(
                {"error": f"Invalid code. {remaining} attempt(s) remaining."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user.set_password(new_password)
        user.save(update_fields=["password"])
        reset.delete()

        update_session_auth_hash(request, user)

        logger.info("Password reset completed for: %s", email)
        return Response({"message": "Password reset successfully."}, status=status.HTTP_200_OK)


class ResendPasswordResetView(APIView):
    permission_classes = [AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset_resend"

    def post(self, request):
        email = request.data.get("email", "").strip().lower()

        generic_response = Response(
            {"message": "If that email is registered, a new reset code has been sent."},
            status=status.HTTP_200_OK,
        )

        try:
            user = User.objects.get(email=email)
        except User.DoesNotExist:
            return generic_response

        if not user.is_active:
            return generic_response

        try:
            reset = PasswordResetCode.objects.get(user=user)
        except PasswordResetCode.DoesNotExist:
            reset = None

        if reset and not reset.can_resend():
            return Response(
                {"error": "Please wait before requesting another code."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        raw_code = PasswordResetCode.create_or_rotate(user)

        try:
            send_password_reset_email(
                recipient=user.email,
                raw_code=raw_code,
                lifetime_minutes=PasswordResetCode.CODE_LIFETIME_MINUTES,
            )
        except RuntimeError:
            return Response(
                {"error": "Could not send email. Please try again shortly."},
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        logger.info("Password reset code resent to: %s", email)
        return generic_response


class DeleteAccountView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "delete_account"

    def post(self, request):
        serializer = DeleteAccountSerializer(
            data=request.data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)

        user = request.user
        email = user.email

        logout(request)
        user.delete()

        logger.info("Account deleted: %s", email)
        return Response(
            {"message": "Account deleted successfully."},
            status=status.HTTP_200_OK,
        )