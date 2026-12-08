import smtplib
from email.message import EmailMessage

from src.auth.config import AuthSettings, get_auth_settings
from src.logger.logger import logger as AppLogger

log = AppLogger("auth.email")


class EmailSender:
    """Send transactional auth emails via SMTP when configured."""

    def __init__(self, settings: AuthSettings | None = None) -> None:
        self._settings = settings or get_auth_settings()

    def send_verification_email(
        self,
        *,
        email: str,
        name: str,
        token: str,
        locale: str = "fr",
    ) -> bool:
        """Send an account verification link. Returns True if sent via SMTP."""
        if not self._settings.smtp_host:
            log.log(
                "Verification email skipped: SMTP_HOST is not configured.",
                "INFO",
            )
            return False

        base_url = self._settings.app_base_url.rstrip("/")
        verify_url = f"{base_url}/verify-email?token={token}"

        message = EmailMessage()
        message["From"] = self._settings.smtp_from
        message["To"] = email
        if locale == "fr":
            message["Subject"] = "Confirmez votre compte AREA"
            message.set_content(
                f"Bonjour {name},\n\n"
                f"Confirmez votre adresse email en ouvrant ce lien :\n{verify_url}\n\n"
                f"Ce lien expire dans {self._settings.email_verify_expire_hours} heures.\n"
            )
        else:
            message["Subject"] = "Verify your AREA account"
            message.set_content(
                f"Hello {name},\n\n"
                f"Please verify your email address using this link:\n{verify_url}\n\n"
                f"This link expires in {self._settings.email_verify_expire_hours} hours.\n"
            )

        try:
            with smtplib.SMTP(
                self._settings.smtp_host,
                self._settings.smtp_port,
                timeout=10,
            ) as server:
                if self._settings.smtp_use_tls:
                    server.starttls()
                if self._settings.smtp_user and self._settings.smtp_password:
                    server.login(self._settings.smtp_user, self._settings.smtp_password)
                server.send_message(message)
            return True
        except (smtplib.SMTPException, OSError):
            log.log("Failed to deliver verification email via SMTP.", "ERROR")
            return False


def get_email_sender() -> EmailSender:
    """FastAPI dependency returning the configured EmailSender."""
    return EmailSender()
