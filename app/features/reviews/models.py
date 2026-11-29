from app.extensions import db


class ProductReview(db.Model):
    __tablename__ = "product_reviews"
    __table_args__ = (
        db.UniqueConstraint("user_id", "product_id", name="uq_product_review_user_product"),
    )

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    product_id = db.Column(
        db.Integer,
        db.ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    rating = db.Column(db.SmallInteger, nullable=False)
    title = db.Column(db.String(120), nullable=False)
    comment = db.Column(db.Text, nullable=False)
    created_at = db.Column(
        db.DateTime, nullable=False, server_default=db.func.current_timestamp()
    )

    product = db.relationship("Product", back_populates="review_entries")
    user = db.relationship("User", back_populates="product_reviews")
