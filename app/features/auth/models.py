from app.extensions import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(255), nullable=False, unique=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    email_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=db.false()
    )
    role = db.Column(db.String(20), nullable=False, default="user", server_default="user")
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )

    favorites = db.relationship(
        "Favorite", back_populates="user", cascade="all, delete-orphan"
    )
    product_reviews = db.relationship(
        "ProductReview", back_populates="user", cascade="all, delete-orphan"
    )


class PendingVerification(db.Model):
    __tablename__ = "pending_verifications"

    email = db.Column(db.String(255), primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    otp_hash = db.Column(db.String(255), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)
    resend_count = db.Column(db.Integer, nullable=False, default=1)
    resend_window_started_at = db.Column(db.DateTime, nullable=False)
    last_sent_at = db.Column(db.DateTime, nullable=False)
