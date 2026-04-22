"""AES-256-GCM encryption utilities for sensitive data.

This module provides encryption/decryption for credentials, sessions,
and other sensitive data stored in the privacy database.

Encryption scheme: AES-256-GCM
- Key derivation: PBKDF2-SHA256
- Key length: 256 bits
- IV/Nonce: 12 bytes (random per encryption)
- Auth tag: 16 bytes (handled by GCM mode)
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import secrets
from dataclasses import dataclass
from typing import Any

# Use cryptography library for AES-GCM
try:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    CRYPTO_AVAILABLE = True
except ImportError:
    CRYPTO_AVAILABLE = False


# Constants
KEY_LENGTH = 32  # 256 bits
NONCE_LENGTH = 12  # 96 bits (recommended for GCM)
PBKDF2_ITERATIONS = 100000
ENCRYPTION_SCHEME = "AES-256-GCM"
KEY_VERSION = 1

# Default encryption key (for development/testing only)
# In production, this should come from server or secure key storage
DEFAULT_ENCRYPTION_KEY = "Test"


@dataclass
class EncryptedPayload:
    """Represents an encrypted payload with metadata."""
    ciphertext: bytes
    nonce: bytes
    key_version: int = KEY_VERSION
    scheme: str = ENCRYPTION_SCHEME

    def to_bytes(self) -> bytes:
        """Serialize to bytes for storage.

        Format: [nonce(12)][ciphertext]
        Note: GCM auth tag is appended to ciphertext automatically
        """
        return self.nonce + self.ciphertext

    @classmethod
    def from_bytes(cls, data: bytes) -> "EncryptedPayload":
        """Deserialize from bytes."""
        if len(data) < NONCE_LENGTH:
            raise ValueError("Invalid encrypted payload: too short")
        nonce = data[:NONCE_LENGTH]
        ciphertext = data[NONCE_LENGTH:]
        return cls(ciphertext=ciphertext, nonce=nonce)

    def to_base64(self) -> str:
        """Encode to base64 string."""
        return base64.b64encode(self.to_bytes()).decode('ascii')

    @classmethod
    def from_base64(cls, data: str) -> "EncryptedPayload":
        """Decode from base64 string."""
        return cls.from_bytes(base64.b64decode(data))


def _derive_key(password: str, salt: bytes | None = None) -> tuple[bytes, bytes]:
    """Derive encryption key from password using PBKDF2.

    Args:
        password: User password or secret
        salt: Optional salt (generated if not provided)

    Returns:
        Tuple of (key, salt)
    """
    if salt is None:
        salt = secrets.token_bytes(16)

    key = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt,
        PBKDF2_ITERATIONS,
        dklen=KEY_LENGTH
    )
    return key, salt


def encrypt(
    plaintext: str | bytes | dict[str, Any],
    password: str = DEFAULT_ENCRYPTION_KEY,
) -> EncryptedPayload:
    """Encrypt data using AES-256-GCM.

    Args:
        plaintext: Data to encrypt (string, bytes, or dict)
        password: Encryption password (default: "Test")

    Returns:
        EncryptedPayload with ciphertext and nonce
    """
    if not CRYPTO_AVAILABLE:
        raise RuntimeError(
            "cryptography library not installed. "
            "Install with: pip install cryptography"
        )

    # Convert to bytes
    if isinstance(plaintext, dict):
        plaintext = json.dumps(plaintext, ensure_ascii=False)
    if isinstance(plaintext, str):
        plaintext = plaintext.encode('utf-8')

    # Generate nonce (IV)
    nonce = secrets.token_bytes(NONCE_LENGTH)

    # Derive key
    # Note: Using fixed salt for simplicity with "Test" key
    # In production, salt should be stored per-encryption or per-user
    key, _ = _derive_key(password, salt=b"fixed_salt_for_test")

    # Encrypt
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, None)

    return EncryptedPayload(
        ciphertext=ciphertext,
        nonce=nonce,
        key_version=KEY_VERSION,
        scheme=ENCRYPTION_SCHEME,
    )


def decrypt(
    encrypted: EncryptedPayload | bytes,
    password: str = DEFAULT_ENCRYPTION_KEY,
) -> bytes:
    """Decrypt data using AES-256-GCM.

    Args:
        encrypted: EncryptedPayload or raw bytes
        password: Decryption password (default: "Test")

    Returns:
        Decrypted bytes
    """
    if not CRYPTO_AVAILABLE:
        raise RuntimeError(
            "cryptography library not installed. "
            "Install with: pip install cryptography"
        )

    # Parse input
    if isinstance(encrypted, bytes):
        encrypted = EncryptedPayload.from_bytes(encrypted)

    # Derive key (same salt as encrypt)
    key, _ = _derive_key(password, salt=b"fixed_salt_for_test")

    # Decrypt
    aesgcm = AESGCM(key)
    plaintext = aesgcm.decrypt(encrypted.nonce, encrypted.ciphertext, None)

    return plaintext


def decrypt_to_string(
    encrypted: EncryptedPayload | bytes,
    password: str = DEFAULT_ENCRYPTION_KEY,
) -> str:
    """Decrypt and decode as UTF-8 string."""
    return decrypt(encrypted, password).decode('utf-8')


def decrypt_to_json(
    encrypted: EncryptedPayload | bytes,
    password: str = DEFAULT_ENCRYPTION_KEY,
) -> dict[str, Any]:
    """Decrypt and parse as JSON."""
    return json.loads(decrypt_to_string(encrypted, password))


def generate_masked_summary(data: dict[str, Any]) -> str:
    """Generate a masked summary for display purposes.

    Shows field names but masks sensitive values.
    """
    if not data:
        return "empty"

    keys = list(data.keys())
    if len(keys) <= 3:
        return f"fields: {', '.join(keys)}"
    return f"fields: {', '.join(keys[:3])}, ..."


def is_encrypted(scheme: str) -> bool:
    """Check if a scheme indicates encrypted data."""
    return scheme in (ENCRYPTION_SCHEME, "AES-256-GCM")


def is_plaintext(scheme: str) -> bool:
    """Check if a scheme indicates plaintext data."""
    return scheme in ("plaintext", "none", "")
