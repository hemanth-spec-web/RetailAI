"""
Retail AI - Security and Encryption Utilities.
Provides reversible authenticated encryption for sensitive credentials at rest (RTSP passwords, API keys)
and safe masking utilities for logs, telemetry, and API responses.
"""

import base64
import re
from typing import Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


def _derive_fernet_key(passphrase: str, salt: bytes = b"retail_ai_credential_salt_v1") -> bytes:
    """Derives a deterministic 32-byte Fernet key from a string passphrase."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=100000,
    )
    key = kdf.derive(passphrase.encode("utf-8"))
    return base64.urlsafe_b64encode(key)


def get_cipher(secret_key: Optional[str] = None) -> Fernet:
    """Instantiates a Fernet cipher instance using the configured secret key."""
    from app.core.config import settings
    key_src = secret_key or settings.RTSP_ENCRYPTION_KEY or settings.SECRET_KEY
    fernet_key = _derive_fernet_key(key_src)
    return Fernet(fernet_key)


def encrypt_credential(plain_text: Optional[str], secret_key: Optional[str] = None) -> Optional[str]:
    """Encrypts a sensitive credential or connection string for safe storage at rest."""
    if not plain_text:
        return None
    # If already encrypted with prefix 'enc::', return as is
    if plain_text.startswith("enc::"):
        return plain_text
    cipher = get_cipher(secret_key)
    encrypted = cipher.encrypt(plain_text.encode("utf-8")).decode("utf-8")
    return f"enc::{encrypted}"


def decrypt_credential(cipher_text: Optional[str], secret_key: Optional[str] = None) -> Optional[str]:
    """Decrypts an encrypted credential or connection string for runtime usage."""
    if not cipher_text:
        return None
    if not cipher_text.startswith("enc::"):
        # Plaintext backward compatibility
        return cipher_text
    raw_token = cipher_text[len("enc::"):]
    try:
        cipher = get_cipher(secret_key)
        decrypted = cipher.decrypt(raw_token.encode("utf-8")).decode("utf-8")
        return decrypted
    except Exception:
        # If decryption fails (e.g. key changed), return None or raw to prevent crash
        return None


def mask_sensitive_url(url: Optional[str]) -> Optional[str]:
    """
    Masks credentials in RTSP or HTTP URLs for safe display in logs and API responses.
    Example: 'rtsp://admin:secret123@192.168.1.100:554/stream' -> 'rtsp://admin:****@192.168.1.100:554/stream'
    Also masks encrypted prefix tokens.
    """
    if not url:
        return None
    if url.startswith("enc::"):
        # Decrypt first to mask cleanly if needed
        decrypted = decrypt_credential(url)
        if decrypted:
            url = decrypted
        else:
            return "rtsp://****:****@masked-stream"
    
    # Regex to mask passwords in rtsp://user:pass@host:port or http://user:pass@host
    masked = re.sub(r"://([^:@]+):([^@]+)@", r"://\1:****@", url)
    return masked


def mask_secret_tokens(text: str) -> str:
    """Masks authorization headers, bearer tokens, API keys in text logs."""
    if not text:
        return text
    # Mask Bearer tokens
    text = re.sub(r"(Bearer\s+)[A-Za-z0-9\-_.]+", r"\1[MASKED_TOKEN]", text, flags=re.IGNORECASE)
    # Mask passwords / secret_key / api_key query params or JSON or key: value
    text = re.sub(r'(["\']?(?:password|secret|api_key|key|token)["\']?\s*[:=]\s*["\']?)([^"\', \r\n}]+)(["\']?)', r'\1[MASKED]\3', text, flags=re.IGNORECASE)
    # Mask RTSP credentials
    text = re.sub(r"rtsp://([^:@]+):([^@]+)@", r"rtsp://\1:****@", text)
    return text
