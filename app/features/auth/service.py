import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app, request
from werkzeug.security import check_password_hash, generate_password_hash

from app.core.responses import error_response, success_response
from app.extensions import db
from app.features.auth.email_service import EmailDeliveryError, send_otp_email
from app.features.auth.models import PendingVerification, User



def _auth_cookie_options():
    return {
        "httponly": True,
        "secure": current_app.config["AUTH_COOKIE_SECURE"],
        "samesite": current_app.config["AUTH_COOKIE_SAMESITE"],
        "path": "/",
    }


def _make_access_token(user):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(hours=current_app.config["AUTH_TOKEN_EXPIRY_HOURS"])
    return jwt.encode(
        {"sub": str(user.id), "iat": now, "exp": expires_at, "type": "access"},
        current_app.config["SECRET_KEY"],
        algorithm="HS256",
    )


def _user_from_cookie():
    token = request.cookies.get(current_app.config["AUTH_COOKIE_NAME"])
    if not token:
        return None

    try:
        payload = jwt.decode(
            token,
            current_app.config["SECRET_KEY"],
            algorithms=["HS256"],
        )
        return db.session.get(User, int(payload["sub"]))
    except (jwt.InvalidTokenError, KeyError, TypeError, ValueError):
        return None


def login(data):
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))
    if not email or not password:
        return error_response("Enter your email and password.", 400, "MISSING_CREDENTIALS")

    user = User.query.filter_by(email=email).first()
    if not user or not check_password_hash(user.password_hash, password):
        return error_response("Email or password is incorrect.", 401, "INVALID_CREDENTIALS")
    if not user.email_verified:
        return error_response("Verify your email before logging in.", 403, "EMAIL_NOT_VERIFIED")

    response, status = success_response(
        "Logged in successfully.",
        {"user": {"id": user.id, "name": user.name, "email": user.email, "role": user.role}},
    )
    response.set_cookie(
        current_app.config["AUTH_COOKIE_NAME"],
        _make_access_token(user),
        max_age=current_app.config["AUTH_TOKEN_EXPIRY_HOURS"] * 60 * 60,
        **_auth_cookie_options(),
    )
    return response, status


def get_authenticated_user():
    return _user_from_cookie()


def current_user():
    user = get_authenticated_user()
    if not user:
        return error_response("You must be logged in.", 401, "AUTH_REQUIRED")

    return success_response(
        "Current user loaded.",
        {"id": user.id, "name": user.name, "email": user.email, "role": user.role},
    )


def logout():
    response, status = success_response("Logged out successfully.")
    response.delete_cookie(
        current_app.config["AUTH_COOKIE_NAME"],
        **_auth_cookie_options(),
    )
    return response, status


def _now():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _new_otp():
    return f"{secrets.randbelow(1_000_000):06d}"


def register(data):
    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip().lower()
    password = str(data.get("password", ""))

    if len(name) < 3:
        return error_response("Name must be at least 3 characters.", 400, "INVALID_NAME")
    if len(email) > 254 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return error_response("Enter a valid email address.", 400, "INVALID_EMAIL")
    if len(password) < 8 or len(password) > 128:
        return error_response("Password must be between 8 and 128 characters.", 400, "INVALID_PASSWORD")

    if User.query.filter_by(email=email).first():
        return error_response("This email is already registered.", 409, "EMAIL_EXISTS")

    now = _now()
    pending = PendingVerification.query.filter_by(email=email).first()
    if pending and pending.expires_at > now:
        return error_response(
            "A verification code is already pending. Request a new code if needed.",
            409,
            "VERIFICATION_PENDING",
        )
    if pending:
        db.session.delete(pending)

    code = _new_otp()
    pending = PendingVerification(
        email=email,
        name=name,
        password_hash=generate_password_hash(password),
        otp_hash=generate_password_hash(code),
        expires_at=now + timedelta(minutes=current_app.config["OTP_EXPIRY_MINUTES"]),
        attempts=0,
        resend_count=1,
        resend_window_started_at=now,
        last_sent_at=now,
    )
    db.session.add(pending)
    db.session.commit()

    try:
        send_otp_email(email, code)
    except EmailDeliveryError:
        db.session.delete(pending)
        db.session.commit()
        return error_response(
            "We couldn't send the verification email. Check the email settings and try again.",
            503,
            "EMAIL_UNAVAILABLE",
        )

    return success_response(
        "A verification code was sent to your email.",
        {"email": email, "expiresInMinutes": current_app.config["OTP_EXPIRY_MINUTES"]},
        202,
    )


def verify_email(data):
    email = str(data.get("email", "")).strip().lower()
    code = str(data.get("code", "")).strip()
    if not email or not re.fullmatch(r"\d{6}", code):
        return error_response("Enter your email and the 6-digit code.", 400, "INVALID_CODE")

    pending = PendingVerification.query.filter_by(email=email).first()
    if not pending:
        return error_response("No pending verification was found.", 404, "VERIFICATION_NOT_FOUND")

    now = _now()
    if pending.expires_at <= now:
        db.session.delete(pending)
        db.session.commit()
        return error_response("The code expired. Request a new one.", 400, "OTP_EXPIRED")

    if pending.attempts >= current_app.config["OTP_MAX_ATTEMPTS"]:
        return error_response("Too many incorrect codes. Request a new one.", 429, "OTP_ATTEMPTS_EXCEEDED")

    if not check_password_hash(pending.otp_hash, code):
        pending.attempts += 1
        db.session.commit()
        return error_response("The verification code is incorrect.", 400, "OTP_INVALID")

    if User.query.filter_by(email=email).first():
        db.session.delete(pending)
        db.session.commit()
        return error_response("This email is already registered.", 409, "EMAIL_EXISTS")

    user = User(
        name=pending.name,
        email=pending.email,
        password_hash=pending.password_hash,
        email_verified=True,
    )
    db.session.add(user)
    db.session.delete(pending)
    db.session.commit()

    return success_response(
        "Email verified and account created.",
        {"id": user.id, "name": user.name, "email": user.email},
        201,
    )


def resend_code(data):
    email = str(data.get("email", "")).strip().lower()
    if not email:
        return error_response("Enter your email address.", 400, "INVALID_EMAIL")

    pending = PendingVerification.query.filter_by(email=email).first()
    if not pending:
        return error_response("No pending verification was found.", 404, "VERIFICATION_NOT_FOUND")

    now = _now()
    if pending.expires_at <= now:
        db.session.delete(pending)
        db.session.commit()
        return error_response("Start registration again to request a new code.", 400, "OTP_EXPIRED")

    wait_seconds = current_app.config["OTP_RESEND_COOLDOWN_SECONDS"]
    elapsed = (now - pending.last_sent_at).total_seconds()
    if elapsed < wait_seconds:
        retry_after = int(wait_seconds - elapsed) + 1
        return error_response(
            f"Please wait {retry_after} seconds before requesting another code.",
            429,
            "OTP_RESEND_COOLDOWN",
        )

    if now - pending.resend_window_started_at >= timedelta(hours=1):
        pending.resend_window_started_at = now
        pending.resend_count = 0
    if pending.resend_count >= current_app.config["OTP_MAX_SENDS_PER_HOUR"]:
        return error_response("Too many codes requested. Try again in an hour.", 429, "OTP_SEND_LIMIT")

    code = _new_otp()
    pending.otp_hash = generate_password_hash(code)
    pending.expires_at = now + timedelta(minutes=current_app.config["OTP_EXPIRY_MINUTES"])
    pending.attempts = 0
    pending.resend_count += 1
    pending.last_sent_at = now
    db.session.commit()

    try:
        send_otp_email(email, code)
    except EmailDeliveryError:
        return error_response("We couldn't send the verification email. Try again later.", 503, "EMAIL_UNAVAILABLE")

    return success_response(
        "A new verification code was sent.",
        {"email": email, "expiresInMinutes": current_app.config["OTP_EXPIRY_MINUTES"]},
    )
