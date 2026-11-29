from flask import Blueprint

from app.features.auth.controller import (
    current_user_request,
    login_request,
    logout_request,
    register_request,
    resend_code_request,
    verify_email_request,
)


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.post("/register")
def register_route():
    return register_request()


@auth_bp.post("/verify-email")
def verify_email_route():
    return verify_email_request()


@auth_bp.post("/resend-otp")
def resend_code_route():
    return resend_code_request()


@auth_bp.post("/login")
def login_route():
    return login_request()


@auth_bp.get("/me")
def current_user_route():
    return current_user_request()


@auth_bp.post("/logout")
def logout_route():
    return logout_request()
