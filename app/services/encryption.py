"""Fernet encryption for sensitive config fields (e.g. email_config)."""

import json

from cryptography.fernet import Fernet, InvalidToken
import structlog

from app.config import get_settings

logger = structlog.get_logger()


def _get_fernet() -> Fernet | None:
    """Return a Fernet instance if an encryption key is configured."""
    key = get_settings().encryption_key
    if not key:
        return None
    return Fernet(key.encode())


def generate_encryption_key() -> str:
    """Generate a new Fernet encryption key."""
    return Fernet.generate_key().decode()


def encrypt_dict(data: dict) -> str:
    """Encrypt a dict as a Fernet-encrypted JSON string.

    If no encryption key is configured, returns plain JSON.
    """
    json_bytes = json.dumps(data).encode()
    fernet = _get_fernet()
    if fernet is None:
        return json_bytes.decode()
    return fernet.encrypt(json_bytes).decode()


def decrypt_dict(token: str) -> dict:
    """Decrypt a Fernet-encrypted JSON string back to a dict.

    If no encryption key is configured or decryption fails
    (e.g. data was stored unencrypted), tries to parse as plain JSON.
    """
    fernet = _get_fernet()
    if fernet is not None:
        try:
            decrypted = fernet.decrypt(token.encode())
            return json.loads(decrypted)
        except InvalidToken:
            # Data may have been stored before encryption was enabled
            logger.warning("Fernet decryption failed, trying plain JSON")

    try:
        return json.loads(token)
    except (json.JSONDecodeError, TypeError):
        logger.error("Failed to decrypt or parse config value")
        return {}
