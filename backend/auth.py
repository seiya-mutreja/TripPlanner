# Passwords and login sessions.
# Passwords are stored only as Argon2 hashes. The browser holds a random token in an
# HttpOnly cookie, and the database stores only that token's SHA-256 hash, so a leaked
# database contains neither usable passwords nor usable sessions.
import hashlib
import os
import secrets
import time

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, HTTPException, Response
from sqlalchemy import text

from db import engine, fetch_all

COOKIE_NAME = "session"
SESSION_SECONDS = 7 * 24 * 60 * 60
COOKIE_SECURE = os.environ.get("COOKIE_SECURE", "false").lower() == "true"

MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 15 * 60

hasher = PasswordHasher()
# Verified against when the email is unknown, so both cases take the same time
DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))

failed_logins = {}  # email -> (count, time of first failure)


def hash_password(password):
    return hasher.hash(password)


def password_matches(stored_hash, password):
    try:
        return hasher.verify(stored_hash or DUMMY_HASH, password) and stored_hash is not None
    except (VerificationError, InvalidHashError):
        return False


def login_locked(email):
    count, first = failed_logins.get(email, (0, 0))
    if time.time() - first > LOCKOUT_SECONDS:
        failed_logins.pop(email, None)
        return False
    return count >= MAX_FAILED_LOGINS


def record_login_failure(email):
    now = time.time()
    if len(failed_logins) > 10_000:  # keep memory bounded if someone tries endless addresses
        for key, (_, first) in list(failed_logins.items()):
            if now - first > LOCKOUT_SECONDS:
                del failed_logins[key]
    count, first = failed_logins.get(email, (0, now))
    failed_logins[email] = (count + 1, first)


def clear_login_failures(email):
    failed_logins.pop(email, None)


def token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(conn, response: Response, user_id):
    """Create a session in the caller's transaction and set the browser's cookie."""
    now = int(time.time())
    token = secrets.token_urlsafe(32)
    conn.execute(text("DELETE FROM Sessions WHERE expires_at < :now"), {"now": now})
    conn.execute(
        text("INSERT INTO Sessions (token_hash, user_id, expires_at) VALUES (:hash, :user_id, :expires)"),
        {"hash": token_hash(token), "user_id": user_id, "expires": now + SESSION_SECONDS},
    )
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=SESSION_SECONDS,
        httponly=True,  # page scripts can't read it, so an XSS bug can't steal it
        samesite="lax",  # other sites can't send POST/PUT/DELETE with it (CSRF)
        secure=COOKIE_SECURE,
        path="/",
    )


def end_session(response: Response, token):
    if token:
        with engine.begin() as conn:
            conn.execute(text("DELETE FROM Sessions WHERE token_hash = :hash"), {"hash": token_hash(token)})
    response.delete_cookie(COOKIE_NAME, path="/")


def user_from_token(token):
    if not token:
        return None
    rows = fetch_all(
        """
        SELECT u.user_id, u.name, u.email
        FROM Sessions s
        JOIN Users u ON u.user_id = s.user_id
        WHERE s.token_hash = :hash AND s.expires_at > :now
        """,
        {"hash": token_hash(token), "now": int(time.time())},
    )
    return rows[0] if rows else None


def current_user(session: str | None = Cookie(default=None)):
    """Route dependency: the logged-in user, or a 401."""
    user = user_from_token(session)
    if user is None:
        raise HTTPException(401, "Please log in")
    return user
