from flask import Flask, current_app
from werkzeug.exceptions import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import Config
from app.core.responses import error_response, success_response
from app.extensions import cors, db, migrate
from app.features.auth.models import PendingVerification, User
from app.features.favorites.models import Favorite
from app.features.products.models import Product
from app.features.reviews.models import ProductReview
from app.features.auth.routes import auth_bp
from app.features.products.routes import products_bp
from app.features.favorites.routes import favorites_bp
from app.features.ai_chat.routes import ai_chat_bp
from app.features.reviews.routes import reviews_bp


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    migrate.init_app(app, db)
    cors.init_app(
        app,
        origins=app.config["FRONTEND_ORIGINS"],
        supports_credentials=True,
    )
    app.register_blueprint(auth_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(ai_chat_bp)
    app.register_blueprint(reviews_bp)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        status = error.code or 500
        error_messages = {
            400: ("The request is invalid.", "BAD_REQUEST"),
            404: ("API route not found.", "ROUTE_NOT_FOUND"),
            405: ("This method is not allowed for this route.", "METHOD_NOT_ALLOWED"),
        }
        message, code = error_messages.get(
            status,
            (error.description or "The request could not be completed.", "HTTP_ERROR"),
        )
        return error_response(message, status, code)

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        current_app.logger.exception("Unhandled API error")
        return error_response(
            "An unexpected server error occurred.",
            500,
            "INTERNAL_SERVER_ERROR",
        )

    @app.get("/api/v1/health")
    def health_check():
        return success_response("API is healthy.", {"status": "ok"})

    @app.get("/api/v1/health/database")
    def database_health_check():
        try:
            db.session.execute(text("SELECT 1"))
            return success_response("Database is connected.", {"database": "connected"})
        except SQLAlchemyError:
            db.session.rollback()
            current_app.logger.exception("Database health check failed")
            return error_response("Database connection is unavailable.", 503, "DATABASE_UNAVAILABLE")

    return app

