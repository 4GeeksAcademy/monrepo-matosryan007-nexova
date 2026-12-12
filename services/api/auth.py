"""TinyDB-backed users/profiles and JWT authentication."""
from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt

log = logging.getLogger("nexova.auth")
SECRET_KEY = os.getenv("JWT_SECRET_KEY")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")))
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def require_secret() -> str:
    """The signing key, or a loud log plus a 503. A missing key is a server misconfiguration, not a
    caller mistake, so it must not look like "wrong credentials" (401)."""
    if not SECRET_KEY:
        log.error("JWT_SECRET_KEY is not set: sign-in and every protected route are unavailable. Set it and restart.")
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Sign-in is temporarily unavailable. Please try again later.")
    return SECRET_KEY


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 310_000)
    return f"pbkdf2_sha256$310000${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, rounds, salt, digest = stored.split("$")
        candidate = hashlib.pbkdf2_hmac(scheme.removeprefix("pbkdf2_"), password.encode(), bytes.fromhex(salt), int(rounds)).hex()
        return hmac.compare_digest(candidate, digest)
    except (ValueError, TypeError):
        return False


def create_access_token(user_id: int, token_version: int = 0) -> str:
    secret = require_secret()
    expires = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode({"sub": str(user_id), "pv": token_version, "exp": expires}, secret, algorithm=ALGORITHM)


def get_current_user(request: Request, token: Annotated[str, Depends(oauth2_scheme)]):
    from user_store import UserStore

    credentials_error = HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication credentials", headers={"WWW-Authenticate": "Bearer"})
    secret = require_secret()
    try:
        payload = jwt.decode(token, secret, algorithms=[ALGORITHM])
        user_id = int(payload.get("sub", ""))
        token_version = int(payload.get("pv", 0))
    except (JWTError, ValueError, TypeError):
        raise credentials_error from None
    user = UserStore.from_request(request).get_auth_user(user_id)
    # A password change/reset bumps token_version, which retires every token issued before it.
    if user is None or user.get("token_version", 0) != token_version:
        raise credentials_error
    return user
