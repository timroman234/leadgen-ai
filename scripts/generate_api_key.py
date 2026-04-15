"""Utility to generate API keys for Speed to Lead."""

import hashlib
import secrets
import sys


def generate_api_key(prefix: str = "stl_test_") -> str:
    return f"{prefix}{secrets.token_urlsafe(32)}"


def hash_api_key(key: str) -> str:
    """Hash an API key with SHA-256."""
    return hashlib.sha256(key.encode()).hexdigest()


def get_key_prefix(key: str) -> str:
    """Extract a display prefix (first 12 chars) from a key."""
    return key[:12]


if __name__ == "__main__":
    prefix = sys.argv[1] if len(sys.argv) > 1 else "stl_test_"
    key = generate_api_key(prefix)
    print(f"Generated API key: {key}")
    print(f"Prefix:            {get_key_prefix(key)}")
    print(f"SHA-256 hash:      {hash_api_key(key)}")
