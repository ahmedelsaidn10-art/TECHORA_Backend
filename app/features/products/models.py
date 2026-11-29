from app.extensions import db


class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(200), nullable=False)
    brand = db.Column(db.String(120), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    price = db.Column(db.Numeric(12, 2), nullable=False)
    price_egp = db.Column(db.Numeric(12, 2))
    rating = db.Column(db.Numeric(3, 2), nullable=False, default=0)
    reviews = db.Column(db.Integer, nullable=False, default=0)
    specs = db.Column(db.Text)
    image = db.Column(db.String(500), nullable=False)
    badge = db.Column(db.String(120))
    gallery = db.Column(db.JSON, nullable=False, default=list)
    details = db.Column(db.JSON, nullable=False, default=dict)

    favorites = db.relationship("Favorite", back_populates="product")

    review_entries = db.relationship(
        "ProductReview", back_populates="product", cascade="all, delete-orphan"
    )
