# Sign up, log in, log out and "who am I" under /api/auth.
from fastapi import APIRouter, Cookie, HTTPException, Response
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from auth import (
    clear_login_failures,
    end_session,
    hash_password,
    login_locked,
    password_matches,
    record_login_failure,
    start_session,
    user_from_token,
)
from db import engine, fetch_all
from models import LoginIn, SignupIn

router = APIRouter(prefix="/api/auth")


@router.post("/signup", status_code=201)
def signup(body: SignupIn, response: Response):
    try:
        with engine.begin() as conn:
            user_id = conn.execute(
                text(
                    """
                    INSERT INTO Users (name, email, password_hash)
                    VALUES (:name, :email, :password_hash)
                    RETURNING user_id
                    """
                ),
                {"name": body.name, "email": body.email, "password_hash": hash_password(body.password)},
            ).scalar_one()
            # Connect trips where someone already listed this email as a companion.
            # The email isn't verified: see "Known limitations" in the README.
            conn.execute(
                text("UPDATE TripTravelers SET user_id = :user_id WHERE email = :email AND user_id IS NULL"),
                {"user_id": user_id, "email": body.email},
            )
            start_session(conn, response, user_id)
    except IntegrityError:
        raise HTTPException(409, "An account with this email already exists")
    return {"user_id": user_id, "name": body.name, "email": body.email}


@router.post("/login")
def login(body: LoginIn, response: Response):
    # Same message for a wrong password and an unknown email, so neither reveals who has an account
    bad_login = HTTPException(401, "Incorrect email or password")

    if login_locked(body.email):
        raise HTTPException(429, "Too many failed attempts. Please try again in 15 minutes.")

    rows = fetch_all(
        "SELECT user_id, name, email, password_hash FROM Users WHERE email = :email",
        {"email": body.email},
    )
    user = rows[0] if rows else None
    if not password_matches(user["password_hash"] if user else None, body.password):
        record_login_failure(body.email)
        raise bad_login

    clear_login_failures(body.email)
    with engine.begin() as conn:
        start_session(conn, response, user["user_id"])
    return {"user_id": user["user_id"], "name": user["name"], "email": user["email"]}


@router.post("/logout")
def logout(response: Response, session: str | None = Cookie(default=None)):
    end_session(response, session)
    return {"logged_out": True}


@router.get("/me")
def me(session: str | None = Cookie(default=None)):
    """The logged-in user, or null. A 200 either way: being logged out isn't an error here."""
    return {"user": user_from_token(session)}

