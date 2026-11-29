from flask import request

from app.features.auth.service import current_user, login, logout, register, resend_code, verify_email


def _request_data():
    return request.get_json(silent=True) or {}


def register_request():
    return register(_request_data())


def verify_email_request():
    return verify_email(_request_data())


def resend_code_request():
    return resend_code(_request_data())


def login_request():
    return login(_request_data())


def current_user_request():
    return current_user()


def logout_request():
    return logout()
