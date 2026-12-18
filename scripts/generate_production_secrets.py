#!/usr/bin/env python3
"""
Retail AI — Production Secret Key Generator
============================================
Generates cryptographically strong random nonces for:
1. SECRET_KEY (JWT authentication signing, 64-hex / 256-bit)
2. RTSP_ENCRYPTION_KEY (Fernet camera password encryption at rest, base64 url-safe)

Usage:
  python scripts/generate_production_secrets.py

IMPORTANT:
  Copy the generated keys directly to your secure server environment or deployment .env.
  DO NOT commit generated secrets to version control.
"""

import os
import secrets
import base64


def generate_secrets():
    # 1. JWT Secret Key (64-character hex string = 32 bytes of entropy)
    jwt_secret = secrets.token_hex(32)

    # 2. Fernet 32-byte url-safe base64 encryption key
    fernet_key = base64.urlsafe_b64encode(os.urandom(32)).decode("utf-8")

    print("\n" + "=" * 74)
    print("  RETAIL AI — CRYPTOGRAPHIC PRODUCTION SECRETS GENERATOR")
    print("=" * 74)
    print("\n[+] Generated SECRET_KEY (JWT Token Signature):")
    print(f"    SECRET_KEY={jwt_secret}")
    print("\n[+] Generated RTSP_ENCRYPTION_KEY (Camera Credential Encryption):")
    print(f"    RTSP_ENCRYPTION_KEY={fernet_key}")
    print("\n" + "-" * 74)
    print("INSTRUCTIONS FOR DEPLOYMENT OPERATOR:")
    print("1. Copy these two lines into your production `.env` on the host server.")
    print("2. Verify that .env is NOT tracked by Git.")
    print("3. Ensure permissions on .env are set to 600 (chmod 600 .env).")
    print("=" * 74 + "\n")


if __name__ == "__main__":
    generate_secrets()
