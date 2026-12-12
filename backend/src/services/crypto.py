import base64
import os
from dataclasses import dataclass

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

_HKDF_SALT = b"area-mvp09-oauth-token-salt-v1"
_HKDF_INFO = b"area-oauth-token-aes256gcm"
_NONCE_BYTES = 12
_KEY_BYTES = 32


class TokenCipherError(Exception):
    """Raised when OAuth2 token or secret encryption/decryption fails."""


class TokenCipherNotConfiguredError(TokenCipherError):
    """Raised when TOKEN_ENCRYPTION_KEY is missing or still a placeholder."""


@dataclass(frozen=True)
class EncryptedValue:
    """AES-256-GCM ciphertext and 96-bit nonce encoded in Base64."""

    ciphertext_b64: str
    nonce_b64: str


class TokenCipher:
    """Authenticated AES-256-GCM cipher for OAuth2 tokens and provider client secrets (SEC-CRYPTO)."""

    def __init__(self, key_material: str | None) -> None:
        self._key_material = (key_material or "").strip()
        self._derived_key: bytes | None = None

    def _get_key(self) -> bytes:
        if self._derived_key is not None:
            return self._derived_key
        if not self._key_material or self._key_material.startswith("[PUT_"):
            raise TokenCipherNotConfiguredError("TOKEN_ENCRYPTION_KEY is not configured.")
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=_KEY_BYTES,
            salt=_HKDF_SALT,
            info=_HKDF_INFO,
        )
        self._derived_key = hkdf.derive(self._key_material.encode("utf-8"))
        return self._derived_key

    def encrypt(self, *, aad: str, plaintext: str) -> EncryptedValue:
        """Encrypt `plaintext` with AES-256-GCM bound to `aad`."""
        aesgcm = AESGCM(self._get_key())
        nonce = os.urandom(_NONCE_BYTES)
        ciphertext = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), aad.encode("utf-8"))
        return EncryptedValue(
            ciphertext_b64=base64.b64encode(ciphertext).decode("ascii"),
            nonce_b64=base64.b64encode(nonce).decode("ascii"),
        )

    def decrypt(self, *, aad: str, ciphertext_b64: str, nonce_b64: str) -> str:
        """Decrypt and authenticate ciphertext bound to `aad`."""
        aesgcm = AESGCM(self._get_key())
        try:
            nonce = base64.b64decode(nonce_b64.encode("ascii"), validate=True)
            ciphertext = base64.b64decode(ciphertext_b64.encode("ascii"), validate=True)
            plaintext = aesgcm.decrypt(nonce, ciphertext, aad.encode("utf-8"))
            return plaintext.decode("utf-8")
        except (ValueError, InvalidTag, UnicodeDecodeError) as exc:
            raise TokenCipherError("Failed to authenticate or decrypt stored secret.") from exc
