import os
import certifi

from sqlalchemy.engine import URL, make_url


class Config:
    ON_VERCEL = os.getenv("VERCEL", "").lower() == "1"
    SECRET_KEY = os.getenv("SECRET_KEY") or (
        None if ON_VERCEL else "local-development-key-change-me"
    )
    if not SECRET_KEY:
        raise RuntimeError("SECRET_KEY must be set in the Vercel environment.")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
    SMTP_USER = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
    EMAIL_FROM = os.getenv("EMAIL_FROM", SMTP_USER)
    OTP_EXPIRY_MINUTES = 10
    OTP_MAX_ATTEMPTS = 5
    OTP_RESEND_COOLDOWN_SECONDS = 60
    OTP_MAX_SENDS_PER_HOUR = 5
    AUTH_COOKIE_NAME = os.getenv("AUTH_COOKIE_NAME", "techora_access_token")
    AUTH_TOKEN_EXPIRY_HOURS = int(os.getenv("AUTH_TOKEN_EXPIRY_HOURS", "24"))
    AUTH_COOKIE_SECURE = os.getenv(
        "AUTH_COOKIE_SECURE", "true" if ON_VERCEL else "false"
    ).lower() == "true"
    AUTH_COOKIE_SAMESITE = os.getenv(
        "AUTH_COOKIE_SAMESITE", "None" if ON_VERCEL else "Lax"
    )

    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
    if DATABASE_URL:
        database_url = make_url(DATABASE_URL)
        database_password = database_url.password or ""

        if database_url.drivername == "mysql":
            database_url = database_url.set(drivername="mysql+pymysql")

        SQLALCHEMY_DATABASE_URI = database_url.set(password=None)
        connect_args = {"password": database_password.encode("utf-8")}
    else:
        if ON_VERCEL:
            required_database_settings = (
                "MYSQL_HOST",
                "MYSQL_PORT",
                "MYSQL_USER",
                "MYSQL_PASSWORD",
                "MYSQL_DATABASE",
            )
            missing_database_settings = [
                setting
                for setting in required_database_settings
                if not os.getenv(setting)
            ]
            if missing_database_settings:
                raise RuntimeError(
                    "Missing Vercel database settings: "
                    + ", ".join(missing_database_settings)
                )

        database_password = os.getenv("MYSQL_PASSWORD", "")
        SQLALCHEMY_DATABASE_URI = URL.create(
            "mysql+pymysql",
            username=os.getenv("MYSQL_USER", "root"),
            host=os.getenv("MYSQL_HOST", "127.0.0.1"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            database=os.getenv("MYSQL_DATABASE", "techora_db"),
        )
        connect_args = {"password": database_password.encode("utf-8")}

        if os.getenv(
            "MYSQL_SSL_ENABLED", "true" if ON_VERCEL else "false"
        ).lower() == "true":
            connect_args["ssl_verify_cert"] = os.getenv(
                "MYSQL_SSL_VERIFY_CERT", "true"
            ).lower() == "true"
            connect_args["ssl_verify_identity"] = os.getenv(
                "MYSQL_SSL_VERIFY_IDENTITY", "true"
            ).lower() == "true"
            ssl_ca = os.getenv("MYSQL_SSL_CA", "certifi").strip()
            if ssl_ca.lower() == "certifi":
                ssl_ca = certifi.where()
            if ssl_ca:
                connect_args["ssl_ca"] = ssl_ca

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_size": int(os.getenv("DB_POOL_SIZE", "5")),
        "max_overflow": int(os.getenv("DB_MAX_OVERFLOW", "10")),
        "pool_recycle": int(os.getenv("DB_POOL_RECYCLE_SECONDS", "1800")),
        # PyMySQL encodes string passwords as latin1; pass UTF-8 bytes instead.
        "connect_args": connect_args,
    }

    OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "")

    configured_frontend_origins = os.getenv("FRONTEND_ORIGINS", "").strip()
    if ON_VERCEL and not configured_frontend_origins:
        raise RuntimeError("FRONTEND_ORIGINS must be set in the Vercel environment.")

    FRONTEND_ORIGINS = [
        origin.strip()
        for origin in (
            configured_frontend_origins
            or "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",")
        if origin.strip()
    ]



