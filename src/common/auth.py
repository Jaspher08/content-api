"""
JWT authentication middleware.
Tokens are signed with HS256 and expire after 24 hours.
"""
import os
import json
import time
import hmac
import hashlib
import base64
from functools import wraps
from src.common.response import error


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _b64url_decode(s: str) -> bytes:
    padding = 4 - len(s) % 4
    return base64.urlsafe_b64decode(s + "=" * padding)


def create_token(user_id: str, email: str) -> str:
    secret = os.environ["JWT_SECRET"].encode()
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode())
    payload = _b64url_encode(json.dumps({
        "sub": user_id,
        "email": email,
        "iat": int(time.time()),
        "exp": int(time.time()) + 86400,  # 24h
    }).encode())
    sig = _b64url_encode(
        hmac.new(secret, f"{header}.{payload}".encode(), hashlib.sha256).digest()
    )
    return f"{header}.{payload}.{sig}"


def verify_token(token: str) -> dict | None:
    try:
        header, payload, sig = token.split(".")
        secret = os.environ["JWT_SECRET"].encode()
        expected = _b64url_encode(
            hmac.new(secret, f"{header}.{payload}".encode(), hashlib.sha256).digest()
        )
        if not hmac.compare_digest(sig, expected):
            return None
        claims = json.loads(_b64url_decode(payload))
        if claims.get("exp", 0) < time.time():
            return None
        return claims
    except Exception:
        return None


def require_auth(fn):
    @wraps(fn)
    def wrapper(event, context):
        auth_header = (event.get("headers") or {}).get("authorization", "")
        if not auth_header.startswith("Bearer "):
            return error("Missing or invalid Authorization header.", 401)
        token = auth_header[7:]
        claims = verify_token(token)
        if not claims:
            return error("Token is invalid or expired.", 401)
        event["_user"] = claims
        return fn(event, context)
    return wrapper
