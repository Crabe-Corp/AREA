import base64
import hashlib
import os
import secrets
from dataclasses import dataclass
from uuid import UUID

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

_HKDF_SALT = b"area-mvp11-webhook-secret-salt-v1"
_HKDF_INFO = b"area-webhook-secret-aes256gcm"
_NONCE_BYTES = 12
_KEY_BYTES = 32
_SECRET_TOKEN_BYTES = 32


class WebhookSecretCipherError(Exception):
    """Raised when webhook secret encryption or decryption fails."""


class WebhookCipherNotConfiguredError(WebhookSecretCipherError):
    """Raised when no encryption key material is configured in the environment."""


@dataclass(frozen=True)
class EncryptedWebhookSecret:
    """AES-256-GCM ciphertext bundle stored in PostgreSQL (never plaintext)."""

    ciphertext_b64: str
    nonce_b64: str
    secret_hash: str


class WebhookSecretCipher:
    """Authenticated AES-256-GCM cipher binding webhook secrets to their hook_id."""

    def __init__(self, key_material: str) -> None:
        self._key_material = key_material.strip()
        self._derived_key: bytes | None = None

    def _get_key(self) -> bytes:
        if self._derived_key is not None:
            return self._derived_key
        if not self._key_material:
            raise WebhookCipherNotConfiguredError(
                "No encryption key configured (set HOOK_SECRET_ENCRYPTION_KEY or INTERNAL_SERVICE_SECRET)."
            )
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=_KEY_BYTES,
            salt=_HKDF_SALT,
            info=_HKDF_INFO,
        )
        self._derived_key = hkdf.derive(self._key_material.encode("utf-8"))
        return self._derived_key

    @staticmethod
    def generate_secret() -> str:
        """Generate a cryptographically secure random webhook secret."""
        return secrets.token_urlsafe(_SECRET_TOKEN_BYTES)

    @staticmethod
    def hash_secret(plaintext: str) -> str:
        """Compute a SHA-256 fingerprint of a webhook secret."""
        return hashlib.sha256(plaintext.encode("utf-8")).hexdigest()

    def encrypt(self, hook_id: UUID, plaintext: str) -> EncryptedWebhookSecret:
        """Encrypt `plaintext` with AES-256-GCM using `hook_id` as AAD."""
        aesgcm = AESGCM(self._get_key())
        nonce = os.urandom(_NONCE_BYTES)
        aad = str(hook_id).encode("utf-8")
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), aad)
        return EncryptedWebhookSecret(
            ciphertext_b64=base64.b64encode(ciphertext).decode("ascii"),
            nonce_b64=base64.b64encode(nonce).decode("ascii"),
            secret_hash=self.hash_secret(plaintext),
        )

    def decrypt(self, hook_id: UUID, ciphertext_b64: str, nonce_b64: str) -> str:
        """Decrypt and authenticate a stored webhook secret bound to `hook_id`."""
        aesgcm = AESGCM(self._get_key())
        aad = str(hook_id).encode("utf-8")
        try:
            nonce = base64.b64decode(nonce_b64.encode("ascii"), validate=True)
            ciphertext = base64.b64decode(ciphertext_b64.encode("ascii"), validate=True)
            plaintext = aesgcm.decrypt(nonce, ciphertext, aad)
            return plaintext.decode("utf-8")
        except (ValueError, InvalidTag, UnicodeDecodeError) as exc:
            raise WebhookSecretCipherError("Failed to authenticate or decrypt webhook secret.") from exc
