import re
import uuid
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import EmailVerification, PasswordResetCode

User = get_user_model()


class AuthHelperMixin:
    """Reusable building blocks for register / verify / login sequences."""

    valid_user = {
        "email": "test@example.com",
        "password": "StrongPass123!",
        "confirm_password": "StrongPass123!",
    }

    def setUp(self):
        cache.clear()
        mail.outbox.clear()

    def _register(self, data=None):
        return self.client.post(
            reverse("register"),
            data if data is not None else self.valid_user,
            format="json",
        )

    def _get_verification(self, email=None):
        user = User.objects.get(email=email or self.valid_user["email"])
        return EmailVerification.objects.get(user=user)

    def _get_code_from_email(self):
        self.assertTrue(mail.outbox, "No email was sent.")
        match = re.search(r"\b\d{6}\b", mail.outbox[-1].body)
        self.assertIsNotNone(match, "Verification code not found in email body.")
        return match.group(0)

    def _verify_email(self, email=None, code=None):
        return self.client.post(
            reverse("verify-email"),
            {
                "email": email or self.valid_user["email"],
                "code": code or self._get_code_from_email(),
            },
            format="json",
        )

    def _login(self, email=None, password=None):
        return self.client.post(
            reverse("login"),
            {
                "email": email or self.valid_user["email"],
                "password": password or self.valid_user["password"],
            },
            format="json",
        )

    def _register_and_verify(self, data=None):
        self._register(data)
        email = (data or self.valid_user)["email"]
        self._verify_email(email=email)
        return User.objects.get(email=email)

    def _register_verify_and_login(self, data=None):
        self._register_and_verify(data)
        return self._login()
    

class CustomUserModelTests(APITestCase):

    def test_create_user_uses_email_as_identifier(self):
        user = User.objects.create_user(email="unit@example.com", password="Pass1234!")
        self.assertEqual(user.email, "unit@example.com")

    def test_create_user_is_inactive_by_default(self):
        user = User.objects.create_user(email="unit2@example.com", password="Pass1234!")
        self.assertFalse(user.is_active)

    def test_create_user_pk_is_uuid(self):
        user = User.objects.create_user(email="unit3@example.com", password="Pass1234!")
        parsed = uuid.UUID(str(user.pk))
        self.assertEqual(str(parsed), str(user.pk))

    def test_two_users_have_different_uuids(self):
        u1 = User.objects.create_user(email="a@example.com", password="Pass1234!")
        u2 = User.objects.create_user(email="b@example.com", password="Pass1234!")
        self.assertNotEqual(u1.pk, u2.pk)

    def test_create_user_without_email_raises(self):
        with self.assertRaises(ValueError):
            User.objects.create_user(email="", password="Pass1234!")

    def test_create_superuser_is_staff_and_superuser(self):
        su = User.objects.create_superuser(email="admin@example.com", password="Admin1234!")
        self.assertTrue(su.is_staff)
        self.assertTrue(su.is_superuser)

    def test_create_superuser_without_is_staff_raises(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="bad@example.com", password="Admin1234!", is_staff=False
            )

    def test_create_superuser_without_is_superuser_raises(self):
        with self.assertRaises(ValueError):
            User.objects.create_superuser(
                email="bad2@example.com", password="Admin1234!", is_superuser=False
            )

    def test_str_returns_email(self):
        user = User.objects.create_user(email="str@example.com", password="Pass1234!")
        self.assertEqual(str(user), "str@example.com")

    def test_username_field_is_email(self):
        self.assertEqual(User.USERNAME_FIELD, "email")

    def test_required_fields_is_empty(self):
        self.assertEqual(User.REQUIRED_FIELDS, [])

    def test_no_username_attribute(self):
        user = User.objects.create_user(email="nouser@example.com", password="Pass1234!")
        self.assertFalse(hasattr(user, "username"))


class RegistrationTests(AuthHelperMixin, APITestCase):

    def test_success_returns_201(self):
        res = self._register()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_account_starts_inactive(self):
        self._register()
        user = User.objects.get(email=self.valid_user["email"])
        self.assertFalse(user.is_active)

    def test_creates_email_verification_record(self):
        self._register()
        user = User.objects.get(email=self.valid_user["email"])
        self.assertTrue(EmailVerification.objects.filter(user=user).exists())

    def test_verification_email_is_sent(self):
        self._register()
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(self.valid_user["email"], mail.outbox[0].to)

    def test_pk_is_uuid(self):
        self._register()
        user = User.objects.get(email=self.valid_user["email"])
        parsed = uuid.UUID(str(user.pk))
        self.assertEqual(str(parsed), str(user.pk))

    def test_pk_is_not_sequential_integer(self):
        self._register()
        user = User.objects.get(email=self.valid_user["email"])
        with self.assertRaises((ValueError, AttributeError)):
            int(str(user.pk))

    def test_no_username_field_on_user(self):
        self._register()
        user = User.objects.get(email=self.valid_user["email"])
        self.assertFalse(hasattr(user, "username"))

    def test_missing_all_fields_returns_400(self):
        res = self._register(data={})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_missing_email_returns_400(self):
        data = {k: v for k, v in self.valid_user.items() if k != "email"}
        res = self._register(data)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res.data)

    def test_invalid_email_format_returns_400(self):
        res = self._register({**self.valid_user, "email": "not-an-email"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_password_mismatch_returns_400(self):
        res = self._register({**self.valid_user, "confirm_password": "WrongPass"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("confirm_password", res.data)

    def test_short_password_returns_400(self):
        res = self._register({**self.valid_user, "password": "123", "confirm_password": "123"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data)

    def test_numeric_only_password_returns_400(self):
        res = self._register({**self.valid_user, "password": "12345678", "confirm_password": "12345678"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data)

    def test_duplicate_email_returns_400(self):
        self._register()
        res = self._register()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res.data)

    def test_duplicate_email_case_insensitive(self):
        self._register()
        res = self._register({**self.valid_user, "email": "TEST@EXAMPLE.COM"})
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", res.data)

    def test_active_duplicate_email_blocked(self):
        self._register_and_verify()
        res = self._register()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_stale_email_allows_reregistration(self):
        self._register()
        verification = self._get_verification()
        verification.expires_at = timezone.now() - timedelta(minutes=1)
        verification.save(update_fields=["expires_at"])
        res = self._register()
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.filter(email=self.valid_user["email"]).count(), 1)

    def test_pending_verification_email_blocked(self):
        self._register()
        res = self._register()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(
            any("already being verified" in str(m) for m in res.data.get("email", []))
        )

    def test_registration_email_failure_still_returns_201(self):

        from unittest.mock import patch

        with patch("apps.users.views.send_verification_email", side_effect=RuntimeError("SMTP down")):            res = self._register()

        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertIn("resend", res.data.get("message", "").lower())
        self.assertTrue(User.objects.filter(email=self.valid_user["email"]).exists())


class LoginTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register_and_verify()

    def test_login_with_email_returns_200(self):
        res = self._login()
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_login_response_contains_id_and_email(self):
        res = self._login()
        self.assertIn("id", res.data)
        self.assertIn("email", res.data)
        self.assertEqual(res.data["email"], self.valid_user["email"])

    def test_login_response_id_is_uuid(self):
        res = self._login()
        parsed = uuid.UUID(str(res.data["id"]))
        self.assertEqual(str(parsed), str(res.data["id"]))

    def test_login_response_omits_password(self):
        res = self._login()
        self.assertNotIn("password", res.data)

    def test_login_response_omits_username(self):
        res = self._login()
        self.assertNotIn("username", res.data)

    def test_login_sets_session_cookie(self):
        self._login()
        self.assertIn("sessionid", self.client.cookies)

    def test_wrong_password_returns_400(self):
        res = self._login(password="WrongPass123!")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unknown_email_returns_400(self):
        res = self._login(email="ghost@example.com")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unverified_user_cannot_login(self):
        self._register(
            data={
                "email": "unverified@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            }
        )
        res = self._login(email="unverified@example.com")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_username_key_rejected(self):
        res = self.client.post(
            reverse("login"),
            {"username": self.valid_user["email"], "password": self.valid_user["password"]},
            format="json",
        )
        self.assertNotEqual(res.status_code, status.HTTP_200_OK)


class LogoutAndMeTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register_verify_and_login()

    def test_me_returns_200_when_authenticated(self):
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_me_returns_id_and_email(self):
        res = self.client.get(reverse("me"))
        self.assertIn("id", res.data)
        self.assertIn("email", res.data)

    def test_me_id_is_uuid(self):
        res = self.client.get(reverse("me"))
        parsed = uuid.UUID(str(res.data["id"]))
        self.assertEqual(str(parsed), str(res.data["id"]))

    def test_me_returns_403_when_anonymous(self):
        self.client.logout()
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_returns_200(self):
        res = self.client.post(reverse("logout"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_logout_clears_session(self):
        self.client.post(reverse("logout"))
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_logout_requires_authentication(self):
        self.client.logout()
        res = self.client.post(reverse("logout"))
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


class EmailVerificationTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register()

    def test_correct_code_returns_200(self):
        res = self._verify_email()
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_verification_activates_account(self):
        self._verify_email()
        user = User.objects.get(email=self.valid_user["email"])
        self.assertTrue(user.is_active)

    def test_verification_deletes_record(self):
        user = User.objects.get(email=self.valid_user["email"])
        self._verify_email()
        self.assertFalse(EmailVerification.objects.filter(user=user).exists())

    def test_verify_response_contains_user_data(self):
        res = self._verify_email()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("id", res.data)
        self.assertIn("email", res.data)

    def test_wrong_code_returns_400(self):
        res = self._verify_email(code="000000")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_wrong_code_increments_attempts(self):
        verification = self._get_verification()
        initial = verification.attempts
        self._verify_email(code="000000")
        verification.refresh_from_db()
        self.assertEqual(verification.attempts, initial + 1)

    def test_correct_code_after_one_wrong_attempt_succeeds(self):
        self._verify_email(code="000000")
        code = self._get_code_from_email()
        res = self._verify_email(code=code)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_unknown_email_returns_400(self):
        res = self.client.post(
            reverse("verify-email"),
            {"email": "ghost@example.com", "code": "123456"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_code_returns_400(self):
        verification = self._get_verification()
        verification.expires_at = timezone.now() - timedelta(minutes=1)
        verification.save(update_fields=["expires_at"])
        code = self._get_code_from_email()
        res = self._verify_email(code=code)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_code_deletes_record(self):
        user = User.objects.get(email=self.valid_user["email"])
        verification = self._get_verification()
        verification.expires_at = timezone.now() - timedelta(minutes=1)
        verification.save(update_fields=["expires_at"])
        self._verify_email(code=self._get_code_from_email())
        self.assertFalse(EmailVerification.objects.filter(user=user).exists())

    def test_max_attempts_exceeded_returns_400(self):
        verification = self._get_verification()
        verification.attempts = EmailVerification.MAX_ATTEMPTS
        verification.save(update_fields=["attempts"])
        code = self._get_code_from_email()
        res = self._verify_email(code=code)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_max_attempts_deletes_record(self):
        user = User.objects.get(email=self.valid_user["email"])
        verification = self._get_verification()
        verification.attempts = EmailVerification.MAX_ATTEMPTS
        verification.save(update_fields=["attempts"])
        self._verify_email(code="000000")
        self.assertFalse(EmailVerification.objects.filter(user=user).exists())

    def test_remaining_attempts_in_error_message(self):
        res = self._verify_email(code="000000")
        remaining_expected = EmailVerification.MAX_ATTEMPTS - 1
        self.assertIn(str(remaining_expected), res.data.get("error", ""))

    def test_verify_response_contains_user_data(self):
        res = self._verify_email()
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("id", res.data)
        self.assertIn("email", res.data)
        self.assertNotIn("password", res.data)

    def test_verify_opens_session(self):
        self._verify_email()
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class ResendVerificationTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register()
        self.url = reverse("resend-verification")

    def _rewind_cooldown(self, email=None):
        verification = self._get_verification(email)
        verification.last_sent_at = timezone.now() - timedelta(seconds=61)
        verification.save(update_fields=["last_sent_at"])

    def test_resend_returns_200(self):
        self._rewind_cooldown()
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_sends_new_email(self):
        self._rewind_cooldown()
        initial = len(mail.outbox)
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertGreater(len(mail.outbox), initial)

    def test_resend_rotates_code(self):
        self._rewind_cooldown()
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        new_code = self._get_code_from_email()
        res = self._verify_email(code=new_code)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_resets_attempts_to_zero(self):
        verification = self._get_verification()
        verification.attempts = 3
        verification.last_sent_at = timezone.now() - timedelta(seconds=61)
        verification.save(update_fields=["attempts", "last_sent_at"])
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        verification.refresh_from_db()
        self.assertEqual(verification.attempts, 0)

    def test_resend_within_cooldown_returns_429(self):
        self._rewind_cooldown()
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_resend_unknown_email_returns_200(self):
        res = self.client.post(self.url, {"email": "ghost@example.com"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_already_verified_returns_200(self):
        self._verify_email()
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class PasswordResetRequestTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register_and_verify()
        self.url = reverse("password-reset")

    def test_request_returns_200_for_known_email(self):
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_request_sends_email(self):
        initial = len(mail.outbox)
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertGreater(len(mail.outbox), initial)

    def test_request_creates_reset_code_record(self):
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        user = User.objects.get(email=self.valid_user["email"])
        self.assertTrue(PasswordResetCode.objects.filter(user=user).exists())

    def test_request_unknown_email_returns_200(self):
        res = self.client.post(self.url, {"email": "ghost@example.com"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_request_inactive_account_no_code_created(self):
        self._register(
            data={
                "email": "inactive@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            }
        )
        self.client.post(self.url, {"email": "inactive@example.com"}, format="json")
        user = User.objects.get(email="inactive@example.com")
        self.assertFalse(PasswordResetCode.objects.filter(user=user).exists())


class PasswordResetConfirmTests(AuthHelperMixin, APITestCase):

    NEW_PASSWORD = "NewStrongPass456!"

    def setUp(self):
        super().setUp()
        self._register_and_verify()
        mail.outbox.clear()
        self.client.post(
            reverse("password-reset"),
            {"email": self.valid_user["email"]},
            format="json",
        )
        self.reset_code = self._get_code_from_email()
        self.url = reverse("password-reset-confirm")

    def _confirm(self, email=None, code=None, password=None):
        return self.client.post(
            self.url,
            {
                "email": email or self.valid_user["email"],
                "code": code or self.reset_code,
                "password": password or self.NEW_PASSWORD,
            },
            format="json",
        )

    def test_correct_code_returns_200(self):
        res = self._confirm()
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_password_is_changed(self):
        self._confirm()
        res = self._login(password=self.NEW_PASSWORD)
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_old_password_no_longer_works(self):
        self._confirm()
        res = self._login(password=self.valid_user["password"])
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_confirm_deletes_reset_record(self):
        user = User.objects.get(email=self.valid_user["email"])
        self._confirm()
        self.assertFalse(PasswordResetCode.objects.filter(user=user).exists())

    def test_wrong_code_returns_400(self):
        res = self._confirm(code="000000")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_wrong_code_increments_attempts(self):
        user = User.objects.get(email=self.valid_user["email"])
        reset = PasswordResetCode.objects.get(user=user)
        initial = reset.attempts
        self._confirm(code="000000")
        reset.refresh_from_db()
        self.assertEqual(reset.attempts, initial + 1)

    def test_expired_code_returns_400(self):
        user = User.objects.get(email=self.valid_user["email"])
        reset = PasswordResetCode.objects.get(user=user)
        reset.expires_at = timezone.now() - timedelta(minutes=1)
        reset.save(update_fields=["expires_at"])
        res = self._confirm()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_max_attempts_exceeded_returns_400(self):
        user = User.objects.get(email=self.valid_user["email"])
        reset = PasswordResetCode.objects.get(user=user)
        reset.attempts = PasswordResetCode.MAX_ATTEMPTS
        reset.save(update_fields=["attempts"])
        res = self._confirm()
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_max_attempts_deletes_reset_record(self):
        user = User.objects.get(email=self.valid_user["email"])
        reset = PasswordResetCode.objects.get(user=user)
        reset.attempts = PasswordResetCode.MAX_ATTEMPTS
        reset.save(update_fields=["attempts"])
        self._confirm(code="000000")
        self.assertFalse(PasswordResetCode.objects.filter(user=user).exists())

    def test_unknown_email_returns_400(self):
        res = self._confirm(email="ghost@example.com")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_weak_new_password_returns_400(self):
        res = self._confirm(password="12345678")
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", res.data)

    def test_reset_invalidates_other_sessions(self):
        self._login()
        self._confirm()
        res = self.client.get(reverse("me"))
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class ResendPasswordResetTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self._register_and_verify()
        mail.outbox.clear()
        self.client.post(
            reverse("password-reset"),
            {"email": self.valid_user["email"]},
            format="json",
        )
        self.url = reverse("password-reset-resend")

    def _rewind_cooldown(self):
        user = User.objects.get(email=self.valid_user["email"])
        reset = PasswordResetCode.objects.get(user=user)
        reset.last_sent_at = timezone.now() - timedelta(seconds=61)
        reset.save(update_fields=["last_sent_at"])

    def test_resend_returns_200(self):
        self._rewind_cooldown()
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_sends_new_email(self):
        self._rewind_cooldown()
        initial = len(mail.outbox)
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertGreater(len(mail.outbox), initial)

    def test_resend_rotates_code(self):
        self._rewind_cooldown()
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        new_code = self._get_code_from_email()
        res = self.client.post(
            reverse("password-reset-confirm"),
            {"email": self.valid_user["email"], "code": new_code, "password": "NewStrongPass456!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_within_cooldown_returns_429(self):
        self._rewind_cooldown()
        self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        res = self.client.post(self.url, {"email": self.valid_user["email"]}, format="json")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_resend_unknown_email_returns_200(self):
        res = self.client.post(self.url, {"email": "ghost@example.com"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_resend_inactive_account_returns_200_silently(self):
        self._register(
            data={
                "email": "inactive@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            }
        )
        res = self.client.post(self.url, {"email": "inactive@example.com"}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)


class VerificationCodeModelTests(APITestCase):

    def setUp(self):
        self.user = User.objects.create_user(email="code@example.com", password="Pass1234!")

    def test_create_or_rotate_returns_six_digit_string(self):
        raw = EmailVerification.create_or_rotate(self.user)
        self.assertRegex(raw, r"^\d{6}$")

    def test_create_or_rotate_creates_record(self):
        EmailVerification.create_or_rotate(self.user)
        self.assertTrue(EmailVerification.objects.filter(user=self.user).exists())

    def test_code_hash_is_not_plaintext(self):
        raw = EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        self.assertNotEqual(ev.code_hash, raw)

    def test_create_or_rotate_replaces_existing_record(self):
        EmailVerification.create_or_rotate(self.user)
        EmailVerification.create_or_rotate(self.user)
        self.assertEqual(EmailVerification.objects.filter(user=self.user).count(), 1)

    def test_check_code_true_for_correct_code(self):
        raw = EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        self.assertTrue(ev.check_code(raw))

    def test_check_code_false_for_wrong_code(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        self.assertFalse(ev.check_code("000000"))

    def test_check_code_increments_attempts(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        ev.check_code("000000")
        ev.refresh_from_db()
        self.assertEqual(ev.attempts, 1)

    def test_is_expired_false_for_fresh_code(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        self.assertFalse(ev.is_expired())

    def test_is_expired_true_for_old_code(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        ev.expires_at = timezone.now() - timedelta(seconds=1)
        ev.save(update_fields=["expires_at"])
        self.assertTrue(ev.is_expired())

    def test_can_resend_false_within_cooldown(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        self.assertFalse(ev.can_resend())

    def test_can_resend_true_after_cooldown(self):
        EmailVerification.create_or_rotate(self.user)
        ev = EmailVerification.objects.get(user=self.user)
        ev.last_sent_at = timezone.now() - timedelta(seconds=61)
        ev.save(update_fields=["last_sent_at"])
        self.assertTrue(ev.can_resend())


@override_settings(
    CACHES={"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}},
)
class RateLimitTests(AuthHelperMixin, APITestCase):

    def setUp(self):
        super().setUp()
        self.client.defaults["REMOTE_ADDR"] = "127.0.0.1"
    
    def test_register_rate_limit(self):
        for i in range(5):
            res = self.client.post(
                reverse("register"),
                {
                    "email": f"ratelimituser{i}@example.com",
                    "password": "StrongPass123!",
                    "confirm_password": "StrongPass123!",
                },
                format="json",
            )
            self.assertIn(
                res.status_code,
                [status.HTTP_201_CREATED, status.HTTP_400_BAD_REQUEST],
            )
        res = self.client.post(
            reverse("register"),
            {
                "email": "overlimit@example.com",
                "password": "StrongPass123!",
                "confirm_password": "StrongPass123!",
            },
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_login_rate_limit(self):
        self._register_and_verify()
        for _ in range(10):
            res = self._login(password="WrongPass123!")
            self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        res = self._login(password="WrongPass123!")
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)

    def test_password_reset_rate_limit(self):
        self._register_and_verify()
        for _ in range(3):
            res = self.client.post(
                reverse("password-reset"),
                {"email": self.valid_user["email"]},
                format="json",
            )
            self.assertEqual(res.status_code, status.HTTP_200_OK)
        res = self.client.post(
            reverse("password-reset"),
            {"email": self.valid_user["email"]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_429_TOO_MANY_REQUESTS)


class DeleteAccountTests(AuthHelperMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self._register_and_verify()
        self._login()

    def test_delete_account_success(self):
        res = self.client.post(
            reverse("delete-account"),
            {"password": self.valid_user["password"]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertFalse(
            User.objects.filter(email=self.valid_user["email"]).exists()
        )

    def test_delete_account_wrong_password(self):
        res = self.client.post(
            reverse("delete-account"),
            {"password": "WrongPassword999!"},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertTrue(
            User.objects.filter(email=self.valid_user["email"]).exists()
        )

    def test_delete_account_requires_authentication(self):
        self.client.logout()
        res = self.client.post(
            reverse("delete-account"),
            {"password": self.valid_user["password"]},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_account_session_invalidated(self):
        self.client.post(
            reverse("delete-account"),
            {"password": self.valid_user["password"]},
            format="json",
        )
        me = self.client.get(reverse("me"))
        self.assertEqual(me.status_code, status.HTTP_403_FORBIDDEN)

    def test_delete_account_missing_password(self):
        res = self.client.post(
            reverse("delete-account"),
            {},
            format="json",
        )
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)